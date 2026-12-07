"""Validators reread the bulletin. They do not accept a well-shaped leader result."""

import json

from tests.conftest import IN_SCOPE, SUBJECT, URL, load_module, mock_bulletin, page


def test_validator_agrees_on_the_same_bulletin(rs, vm):
    mock_bulletin(vm, URL, IN_SCOPE)
    rs.attest_url(SUBJECT, URL)
    assert vm.run_validator() is True


def test_validator_rejects_a_bulletin_that_changed(rs, vm):
    mock_bulletin(vm, URL, IN_SCOPE)
    rs.attest_url(SUBJECT, URL)
    vm.clear_mocks()
    vm.mock_llm(r".*RECALL_SCOPE_LOCATE.*", "{}")
    vm.mock_web(URL, page("Shipping update. Nothing here is a recall."))
    assert vm.run_validator() is False


def test_validator_rejects_a_forged_in_scope_result(rs, vm):
    mock_bulletin(vm, URL, "Shipping update. The Alpine toaster is on sale.")
    rs.attest_url(SUBJECT, URL)
    assert rs.latest_attestation(SUBJECT)["disposition"] == "incomplete"
    real = load_module().decide(IN_SCOPE, load_module().pin_view(
        "Northwind Kettle", "XR-100", "NK-4421", "4B", "US", "2026-03-01"
    ), [])
    assert vm.run_validator(leader_result=real) is False


def test_validator_rejects_an_invented_quote(rs, vm):
    mock_bulletin(vm, URL, IN_SCOPE)
    rs.attest_url(SUBJECT, URL)
    real = load_module().decide(
        IN_SCOPE,
        load_module().pin_view("Northwind Kettle", "XR-100", "NK-4421", "4B", "US", "2026-03-01"),
        [],
    )
    forged = json.loads(json.dumps(real))
    forged["quotes"][0]["quote"] = "This sentence was invented by the leader."
    assert vm.run_validator(leader_result=forged) is False


def test_validator_rejects_a_leader_error_when_the_page_is_readable(rs, vm):
    mock_bulletin(vm, URL, IN_SCOPE)
    rs.attest_url(SUBJECT, URL)
    assert vm.run_validator(leader_error=Exception("bulletin unread")) is False


def test_validator_agrees_when_the_bulletin_is_unreadable(rs, vm):
    mock_bulletin(vm, URL, "down", status=503)
    rs.attest_url(SUBJECT, URL)
    vm.clear_mocks()
    vm.mock_llm(r".*RECALL_SCOPE_LOCATE.*", "{}")
    vm.mock_web(URL, page("down", status=503))
    assert vm.run_validator() is True


def test_validator_agrees_on_stored_text(rs, vm):
    rs.submit_text("kettle-note", IN_SCOPE)
    vm.mock_llm(r".*RECALL_SCOPE_LOCATE.*", "{}")
    rs.attest_text(SUBJECT, "kettle-note")
    assert vm.run_validator() is True


def test_stored_quotes_are_substrings_of_the_visible_bulletin(rs, vm):
    html = "<p>" + IN_SCOPE + "</p>"
    mock_bulletin(vm, URL, html)
    rs.attest_url(SUBJECT, URL)
    stored = rs.latest_attestation(SUBJECT)
    visible = load_module().visible_text(html)
    for item in stored["quotes"]:
        assert item["quote"] in visible
        role = load_module().quote_role(
            item["slot"],
            item["quote"],
            load_module().pin_view("Northwind Kettle", "XR-100", "NK-4421", "4B", "US", "2026-03-01"),
        )
        assert role == item["role"]
    assert vm.run_validator() is True
