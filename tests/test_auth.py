"""Authorization, caps, and pin validation."""

from tests.conftest import (
    CONTRACT,
    SUBJECT,
    account_hex,
    load_module,
    mock_bulletin,
    pin_args,
)


IN_SCOPE = (
    "Consumer warning. Northwind Kettle model XR-100 SKU NK-4421 lot 4B "
    "is recalled in the US as of 2026-03-01."
)


def test_owner_is_the_deployer(rs, direct_alice):
    assert rs.config()["owner"].lower() == account_hex(direct_alice)
    assert rs.config()["paused"] is False
    assert rs.config()["registrars"] == []


def test_stranger_cannot_pause(rs, vm, direct_bob):
    vm.sender = direct_bob
    with vm.expect_revert("not the owner"):
        rs.set_paused(True)


def test_stranger_cannot_set_a_registrar(rs, vm, direct_bob, direct_charlie):
    vm.sender = direct_bob
    with vm.expect_revert("not the owner"):
        rs.set_registrar(direct_charlie, True)


def test_stranger_cannot_pin(rs, vm, direct_bob):
    vm.sender = direct_bob
    with vm.expect_revert("not authorized"):
        rs.pin_subject(*pin_args("other-kettle"))


def test_owner_can_pause_and_pin_stops(rs, vm):
    rs.set_paused(True)
    assert rs.config()["paused"] is True
    with vm.expect_revert("registry is paused"):
        rs.pin_subject(*pin_args("other-kettle"))
    rs.set_paused(False)
    rs.pin_subject(*pin_args("other-kettle"))
    assert "other-kettle" in rs.list_subjects()


def test_attest_stops_while_paused(rs, vm):
    rs.set_paused(True)
    mock_bulletin(vm, "https://bulletins.example.com/kettle", IN_SCOPE)
    with vm.expect_revert("registry is paused"):
        rs.attest_url(SUBJECT, "https://bulletins.example.com/kettle")


def test_registrar_can_pin(rs, vm, direct_bob):
    rs.set_registrar(direct_bob, True)
    assert rs.config()["registrars"] == [account_hex(direct_bob)]
    vm.sender = direct_bob
    rs.pin_subject(*pin_args("registrar-kettle", sku=""))
    assert rs.get_subject("registrar-kettle")["model"] == "XR-100"


def test_owner_registrar_rejection_message(rs, vm, direct_alice):
    with vm.expect_revert("owner is already authorized"):
        rs.set_registrar(direct_alice, True)


def test_remove_registrar(rs, vm, direct_bob):
    rs.set_registrar(direct_bob, True)
    rs.set_registrar(direct_bob, False)
    assert rs.config()["registrars"] == []
    vm.sender = direct_bob
    with vm.expect_revert("not authorized"):
        rs.pin_subject(*pin_args("bob-kettle"))


def test_removing_an_unknown_registrar_reverts(rs, vm, direct_bob):
    with vm.expect_revert("registrar is not set"):
        rs.set_registrar(direct_bob, False)


def test_registrar_list_is_capped(rs, vm, direct_accounts):
    for account in direct_accounts[:8]:
        rs.set_registrar(account, True)
    with vm.expect_revert("registrar list is full"):
        rs.set_registrar(direct_accounts[8], True)


def test_duplicate_subject_reverts(rs, vm):
    with vm.expect_revert("subject already pinned"):
        rs.pin_subject(*pin_args())


def test_bad_subject_id_reverts(rs, vm):
    with vm.expect_revert("invalid subject id"):
        rs.pin_subject(*pin_args("Bad ID"))


def test_pin_requires_a_model_or_sku(rs, vm):
    with vm.expect_revert("pin a model or a sku"):
        rs.pin_subject(*pin_args("no-id", model="", sku=""))


def test_market_must_be_in_the_closed_set(rs, vm):
    with vm.expect_revert("market is not in the closed set"):
        rs.pin_subject(*pin_args("bad-market", market="MX"))


def test_as_of_must_be_a_real_date(rs, vm):
    with vm.expect_revert("as_of must be YYYY-MM-DD"):
        rs.pin_subject(*pin_args("bad-date", as_of="2026-13-01"))


def test_magnitude_pin_is_rejected(rs, vm):
    with vm.expect_revert("unsupported magnitude"):
        rs.pin_subject(*pin_args("mag-model", model="about 100"))


def test_close_and_unknown_subject(rs, vm, direct_alice, direct_bob):
    vm.sender = direct_bob
    with vm.expect_revert("not authorized"):
        rs.close_subject(SUBJECT)
    vm.sender = direct_alice
    rs.close_subject(SUBJECT)
    assert rs.get_subject(SUBJECT)["closed"] is True
    mock_bulletin(vm, "https://bulletins.example.com/kettle", IN_SCOPE)
    with vm.expect_revert("subject is closed"):
        rs.attest_url(SUBJECT, "https://bulletins.example.com/kettle")
    with vm.expect_revert("subject is closed"):
        rs.close_subject(SUBJECT)
    with vm.expect_revert("unknown subject"):
        rs.get_subject("missing-subject")


def test_stranger_cannot_store_text(rs, vm, direct_bob):
    vm.sender = direct_bob
    with vm.expect_revert("not authorized"):
        rs.submit_text("note-1", IN_SCOPE)


def test_text_is_capped_and_rejected_when_huge(rs, vm):
    with vm.expect_revert("text body is too long"):
        rs.submit_text("huge-note", "x" * 12001)
    with vm.expect_revert("text body is empty"):
        rs.submit_text("empty-note", "   ")
    rs.submit_text("note-1", IN_SCOPE)
    with vm.expect_revert("text already stored"):
        rs.submit_text("note-1", IN_SCOPE)
    mod = load_module()
    for index in range(1, mod.MAX_TEXTS):
        rs.submit_text(f"note-{index + 1}", IN_SCOPE + str(index))
    with vm.expect_revert("text registry is full"):
        rs.submit_text("note-overflow", IN_SCOPE)


def test_subject_registry_is_capped(rs, vm):
    mod = load_module()
    for index in range(1, mod.MAX_SUBJECTS):
        rs.pin_subject(*pin_args(f"kettle-{index:02d}"))
    with vm.expect_revert("subject registry is full"):
        rs.pin_subject(*pin_args("kettle-overflow"))


def test_attestation_cap(rs, vm):
    mod = load_module()
    body = IN_SCOPE
    for index in range(mod.MAX_ROUNDS):
        url = f"https://bulletins.example.com/round-{index}"
        mock_bulletin(vm, url, body)
        rs.attest_url(SUBJECT, url)
    url = "https://bulletins.example.com/round-overflow"
    mock_bulletin(vm, url, body)
    with vm.expect_revert("attestation cap reached"):
        rs.attest_url(SUBJECT, url)


def test_non_https_and_localhost_urls_revert(rs, vm):
    with vm.expect_revert("url must be https"):
        rs.attest_url(SUBJECT, "http://bulletins.example.com/kettle")
    with vm.expect_revert("url host is not allowed"):
        rs.attest_url(SUBJECT, "https://localhost/kettle")
    with vm.expect_revert("ip literals are not allowed"):
        rs.attest_url(SUBJECT, "https://203.0.113.10/kettle")


def test_unknown_text_and_void(rs, vm, direct_alice, direct_bob):
    with vm.expect_revert("unknown text"):
        rs.attest_text(SUBJECT, "missing-note")
    rs.submit_text("note-1", IN_SCOPE)
    vm.mock_llm(r".*RECALL_SCOPE_LOCATE.*", "{}")
    aid = rs.attest_text(SUBJECT, "note-1")
    assert rs.get_attestation(aid)["voided"] is False
    vm.sender = direct_bob
    with vm.expect_revert("not authorized"):
        rs.void_attestation(aid)
    vm.sender = direct_alice
    rs.void_attestation(aid)
    assert rs.get_attestation(aid)["voided"] is True
    assert rs.get_attestation(aid)["disposition"] == "in_scope"
    with vm.expect_revert("attestation is void"):
        rs.void_attestation(aid)


def test_contract_source_uses_a_custom_validator(vm):
    text = (CONTRACT and open("contracts/recall_scope.py", encoding="utf-8").read())
    assert "strict_eq" not in text
    assert "run_nondet_unsafe" in text
    assert "require_consistent" in text
