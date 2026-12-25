# Training data licence review — work in progress

This inventory records what was found in the local files; it is not a grant of rights or a completed legal review. Confirm the rights for each source and intended use before sharing data or releasing model weights.

| Source | Local metadata | Follow-up |
| --- | --- | --- |
| African Storybook (`asb_corpus.json`) | All 707 rows claim CC BY 4.0; rows include story URLs and citations. | Verify the licence and full attribution for each original and translated story, including authors and translators. African Storybook's [terms](https://help.africanstorybook.org/terms.html) state that some stories have non-commercial restrictions. Do not assume a site-wide footer applies to every story. |
| Ethio Language Box (`elb_*.json`, `grammar.json`) | Rows say “Open Source” without a specific licence. | Obtain the actual licence or written permission covering the material and intended training and distribution. Its [about page](https://ethiolanguagebox.com/about-us) identifies the project, but does not establish those rights. |
| User-supplied Ethio Language Box course CSV (`.data/english_to_nuer.csv`) | The CSV has no licence field; the source and lesson IDs are preserved in generated provenance. | Confirm permission for collection, model training and any intended redistribution with the rights holder. The file's presence does not establish licence terms. |
| Unified and indexed dictionaries | Entries do not consistently identify a licence or all rights holders. | Identify contributors, source works, and permissions for the dictionary and alternatives. |
| Curated examples and grammar documents | Examples include material from multiple sources, including Bible material; individual examples do not consistently record a licence. | Trace each item to its original source and confirm rights; do not assume all examples inherit one licence. |
| Community corrections | Contributors explicitly confirm permission for training when submitting a correction. | Establish that the contributor can grant permission and document any separate rights needed for publication or model distribution. |

The dataset builder's generic fallback labels are placeholders, not proof of permission. Existing provenance fields help locate sources but do not replace a rights review. Issue #5 remains open until the missing source-specific terms and permissions have been verified.

Run `python -m godeng.license_audit` to inventory the claims, URLs and citations currently recorded in the local JSON files. The report does not decide whether a licence permits training or redistribution; check each original work and obtain any needed permissions.
