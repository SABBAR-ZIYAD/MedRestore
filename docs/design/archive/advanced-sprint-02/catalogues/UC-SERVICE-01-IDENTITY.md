# UC-SERVICE-01 — Identity Service
Proposed for T2.5 validation. Baseline: approved BP-01, BP-07 and T2.4 catalogue.

| Local ID | Use case | Actor | Global trace |
|---|---|---|---|
| ID-01 | Register account | Visitor | UC-01 |
| ID-02 | Log in | Visitor | UC-02 |
| ID-03 | Refresh session | User, Administrator | UC-02 session maintenance |
| ID-04 | Log out | User, Administrator | UC-03 |
| ID-05 | Manage own profile | User, Administrator | UC-04 |
| ID-06 | List accounts | Administrator | UC-20 |
| ID-07 | Manage roles | Administrator | UC-21 |
| ID-08 | Reactivate account | Administrator | UC-22 |
| ID-09 | Suspend account | Administrator | UC-23 |
| ID-10 | Verify active session | API Gateway | FR-05, NFR-01–03 |

Human actors represent logical beneficiaries through the gateway, not direct network access. Roles independent. Refresh requires a valid refresh credential, not an unexpired access JWT. Protected operations require active session and applicable role. Session revocation is mandatory internal behavior on logout or actual status/role change, not an independent actor goal. Bootstrap is internal startup behavior. No new business functionality. No include/extend relationships required. Actor rectangles use UML keyword notation. Source rendered with Graphviz, not independently UML-tool validated.
