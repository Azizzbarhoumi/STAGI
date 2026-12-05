# Use case coverage

This page used to list the use cases of the first diagrams (Entreprise, English UI). It is replaced by the coverage
of the 36 use cases of `docs/PFE_Connect_base_de_travail_UML.md`:

- [deliverables/use_case_coverage.csv](../deliverables/use_case_coverage.csv): for each use case, its actor, its
  endpoints, its screens, its browser test and its status;
- [deliverables/gap_analysis.md](../deliverables/gap_analysis.md): the state before the work and after it;
- [deliverables/api/endpoints_by_use_case.md](../deliverables/api/endpoints_by_use_case.md): the routes by use case.

`scripts/build_deliverables.py` regenerates the CSV and the route list from the running backend and the test results.
