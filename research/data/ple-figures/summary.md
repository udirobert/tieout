# PLE Stage-1 summary

| task_id | contract | role | latest score | status |
|---|---|---|---|---|
| data-hall-mep-routing | checks:solution.py | dev_pool | — | unmeasured |
| fire-test-validation-memo | rubric:workspace_only | canary_6 | 0.3702 | ok |
| data-hall-mep-routing-offset | checks:solution.py | dev_pool | — | unmeasured |
| eor-review-corrections | checks:submission.zip | dev_pool | — | unmeasured |
| foundation-strategy | checks:submission.zip | dev_pool | — | unmeasured |
| landscape-sheet-revision | rubric:workspace_only | dev_pool | — | unmeasured |
| data-center-site-model | checks:model.ifc | dev_pool | — | unmeasured |
| engineers-estimate-check | rubric:mcp+workspace | canary_6 | 0.0000 | not run |
| footing-settlement-verification | rubric:mcp+workspace | dev_pool | — | unmeasured |
| solar-supplemental-review | rubric:mcp+workspace | dev_pool | — | unmeasured |
| solar-witness-test-package | rubric:mcp+workspace | dev_pool | — | unmeasured |
| frame-extension-method | checks:submission.zip | dev_pool | — | unmeasured |
| fire-solve-convergence | rubric:mcp+workspace | dev_pool | — | unmeasured |
| les-mesh-resolution | rubric:mcp+workspace | dev_pool | — | unmeasured |
| mv-conveyance-study | checks:submission.zip | canary_6 | 0.0000 | not run |
| data-hall-device-takeoff | checks:submission.zip | canary_6 | 0.0000 | not run |
| division-26-specifications | checks:submission.zip | dev_pool | — | unmeasured |
| heat-rejection-life-cycle-cost | checks:submission.zip | dev_pool | — | unmeasured |
| cooling-water-flush-plan | checks:submission.zip | dev_pool | — | unmeasured |
| wind-diaphragm-shear | checks:submission.zip | canary_6 | 0.0000 | ok |
| seismic-diaphragm-shear | checks:submission.zip | holdout_5 | — | unmeasured |
| roof-deck-design | checks:submission.zip | holdout_5 | — | unmeasured |
| fill-compaction-acceptance | rubric:mcp+workspace | dev_pool | — | unmeasured |
| shoring-design-verification | rubric:mcp+workspace | holdout_5 | — | unmeasured |
| emergency-spillway-check | rubric:mcp+workspace | dev_pool | — | unmeasured |
| pre-application-capacity-response | rubric:mcp+workspace | dev_pool | — | unmeasured |
| permission-to-operate-memo | rubric:mcp+workspace | holdout_5 | — | unmeasured |
| backfeed-energization-reply | rubric:mcp+workspace | canary_6 | 0.0000 | its image did not build: TOKEN" ]; then git config --global url."https://x-access-token:${UV_GITHUB_TOKEN}@github.com/".insteadOf "https://github.com/"; fi \
 238 | >>>  && ( cd /app/tools/mcp_servers/nextcloud_browser && export NEXTCLOUD_VERSION=31.0.10 && bash scripts/install.sh ) \
 239 | >>>  && rm -f ~/.gitconfig
 240 |     
--------------------
ERROR: failed to build: failed to solve: process "/bin/sh -c export UV_GITHUB_TOKEN=$(cat /run/secrets/github_token 2>/dev/null) && if [ -n \"$UV_GITHUB_TOKEN\" ]; then git config --global url.\"https://x-access-token:${UV_GITHUB_TOKEN}@github.com/\".insteadOf \"https://github.com/\"; fi  && ( cd /app/tools/mcp_servers/nextcloud_browser && export NEXTCLOUD_VERSION=31.0.10 && bash scripts/install.sh )  && rm -f ~/.gitconfig" did not complete successfully: exit code: 8
; rerun to build it again |
| lv-cable-sizing | checks:submission.zip | holdout_5 | — | unmeasured |

- ledger runs: 5
- catalog tasks: 29
- figures: fig1-harness-v2-architecture.svg, fig2-score-vs-cost-pareto.svg, fig3-dev-task-coverage.svg
