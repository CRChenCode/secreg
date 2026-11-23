"""Pinned upstream source identities reviewed before H1 task selection."""

SOURCE_INVENTORY = {
    "virtue_seccodeplt": {
        "repository": "Virtue-AI-HUB/SecCodePLT",
        "revision": "62efb6f03741aa6ae10afa801a7905f734baa3c1",
        "license": "MIT",
        "access": "public metadata; gated files require accepting Hugging Face conditions",
        "selected_cases": [],
    },
    "ucsb_secodeplt": {
        "repository": "UCSB-SURFI/SeCodePLT",
        "revision": "1ad34535557996c84bcfc3bc73afb1b2d4a66cd0",
        "license": "not declared in dataset card metadata; verify before reuse",
        "access": "public",
        "selected_cases": [],
        "note": (
            "This is the current redirect target of secmlr/SecCodePLT and is not the "
            "Virtue-AI-HUB dataset."
        ),
    },
    "cweval": {
        "repository": "Co1lin/CWEval",
        "revision": "e9a2a124c8c53679b6d8d27adfd2f6c40e7576d7",
        "license": "Apache-2.0",
        "access": "public",
        "selected_cases": [],
    },
}
