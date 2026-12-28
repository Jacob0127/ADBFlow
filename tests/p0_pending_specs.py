"""Explicitly unapproved contract-dependent P0/P1 proposals.

This module is not named ``test_*`` and unittest discovery cannot collect it.
The dedicated runner lists these rows as ``PENDING_CONTRACT_DECISION`` /
``SPEC_ONLY``; none is counted as a passing production behavior.
"""

from __future__ import annotations


PENDING_SPECS = [
    {
        "id": "PENDING-B2-OPTION-OPAQUE-BINDING",
        "cr": "CR-B2-01/02",
        "items": ["Item101 BL-02", "Item105"],
        "status": "SPEC_ONLY",
        "proposal": "If Item105 approves a keyed opaque target binding, prove input matches the original target without storing raw SSID; only then archive verified on two trusted satisfying samples.",
        "selection": "UNSELECTED_OPTION_A",
    },
    {
        "id": "PENDING-B2-OPTION-PROHIBIT-ARCHIVE",
        "cr": "CR-B2-01/02",
        "items": ["Item101 BL-02", "Item105"],
        "status": "SPEC_ONLY",
        "proposal": "As an alternative, synchronize the contract to prohibit automatic archival from a later caller target and leave the original intent pending for explicit local disposition.",
        "selection": "UNSELECTED_OPTION_B",
    },
    {
        "id": "PENDING-M2-OFFLINE-DISPOSE",
        "cr": "CR-M2-01",
        "items": ["Item101", "Item105"],
        "status": "SPEC_ONLY",
        "proposal": "A future contract may permit exact-UUID explicit local disposition without live ADB authorization; no offline-dispose semantics are asserted here.",
        "selection": "UNSELECTED",
    },
    {
        "id": "PENDING-M3-UNCERTAIN-VERIFIED-NULL",
        "cr": "CR-M3-01/02",
        "items": ["Item103", "Item105"],
        "status": "SPEC_ONLY",
        "proposal": "A future closed envelope decision may fix verified=null and reason/verified scope mappings for every uncertain outcome; baseline tests avoid claiming approval of that change.",
        "selection": "UNSELECTED",
    },
    {
        "id": "PENDING-M6-PROTECTED-UTF8-SSID",
        "cr": "CR-M6-01/02",
        "items": ["Item103", "Item105"],
        "status": "SPEC_ONLY",
        "proposal": "A future decision may allow protected manual verification of a UTF-8 SSID with spaces without expanding the simple-ASCII open-apply boundary.",
        "selection": "UNSELECTED",
    },
]
