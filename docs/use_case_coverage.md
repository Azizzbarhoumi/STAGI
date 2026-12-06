# Use case coverage

The prototype follows the use cases of the final use case diagram (`docs/diagrams/final/`), numbered CU01 to CU52.
The list lives in `backend/app/cas_utilisation.py`; the numbers 18, 19 and 20 of the first list no longer exist,
and CU33, CU34 and CU35 are kept as included behaviour although the final diagram does not draw them. The mapping from the first numbering
(the 36 use cases of `docs/PFE_Connect_base_de_travail_UML.md`) is in
[use_case_renumbering.md](use_case_renumbering.md); what the diagrams still need is in
[diagram_changes_needed.md](diagram_changes_needed.md).

- [deliverables/use_case_coverage.csv](../deliverables/use_case_coverage.csv): for each use case, its actor, its
  endpoints, its screens, its browser test and its status;
- [deliverables/api/endpoints_by_use_case.md](../deliverables/api/endpoints_by_use_case.md): the routes by use case;
- [deliverables/gap_analysis.md](../deliverables/gap_analysis.md): the state before the work and after it (written
  with the first numbering, kept as it was).

`scripts/build_deliverables.py` regenerates the CSV and the route list from the running backend and the test results.
`tests/test_use_case_numbers.py` fails when this page, the CSV, a screen or an API route names a number outside the
list.
