# Limits

Read this with the [Command boundary](command-boundary.md). It is not a second workflow.

| Fact | Rule |
| --- | --- |
| Publishable | Edit placement only when version 6 is in `policy.publishable`. Otherwise stop with the sentence in the skill. Do not edit the file. |
| Scope | Only `deployment.placement` of the file the user named. |
| Ids | Manager ids, countries, and builds come from the user or from JSON just read. Never invent one. |
| Manager fleet, count above 0 | `available` is true and `eligibleMembers` is an integer greater than 0. You may write that manager id. Also tell the user `placeableMembers`. |
| Manager fleet, count 0 | `available` is true and `eligibleMembers` is 0. Tell the user the count is 0. Do not write the rule. |
| Manager fleet, unavailable | `available` is false, or `eligibleMembers` is null. Unavailable is not 0. Tell the user, including `unavailableReason` when it is a string. Do not write the rule. |
| JavaScript Lite `held` | No explicit Lite rule. Either writes no `processor_type` rule and runs on Core. Say so when the user asks for Lite. Do not write the value `lite`. |
| Field bounds | [Retained Application Manifest V6](https://docs.proof.computer/liskov/reference/manifest-v6). Do not copy its rows. |
| Publish | liskov-publish. This skill does not publish. |

A fixture under `assets/fixtures/` is an offline sample. It is not a live recording and not a default organization.

## One next action for a refusal

Explain the code in the CLI JSON. Do not invent a code. Do not invent a retry. The one next action is the row for that code. Any other code on the same read takes the one next step the manifest page names for it, and no other retry.

| Code | One next action |
| --- | --- |
| `processor_build_below_floor` | Lower `minimums.acurastProcessorBuild`. |
| `processor_build_excluded` | Remove that excluded build. |
| `processor_build_not_android` | Remove the build rules. |
| `android_major_below_floor` | Lower `minimums.androidMajor`. |
| `android_major_unavailable` | Remove `minimums.androidMajor`. |
| `android_major_not_android` | Remove `minimums.androidMajor`. |
| `required_manager_spread_unsatisfied` | Review the required manager spread rule. |
| `inbound_fleet_empty` | Review the inbound allow rule. The read does not say how many processors would qualify. |

`launchReason` `inbound_fleet_empty` with `placementCode` `placement_no_eligible_candidate` is the inbound row. The manifest page says the per-candidate inbound reason names are unavailable, and where the six processor-criteria reasons appear in the CLI is unavailable. When the JSON does not include a code, do not invent it.
