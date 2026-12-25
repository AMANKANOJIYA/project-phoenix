#!/usr/bin/env bash
#
# Sets up GitHub for Project Phoenix: labels, milestones, the "Phoenix" project,
# the week-1 issues and protection for main (D-033, docs/agile.md).
#
# BEFORE RUNNING:
#   1. gh auth refresh -s project      (adds the project scope to your gh login)
#   2. Log gh in as the repository owner: the project is owned by that user.
#   3. Merge the PR that adds the `ci-ok` job first. Protection requires that check,
#      so a PR whose CI has no `ci-ok` job can never be merged.
#
# Usage: bash scripts/setup-github.sh
#
# Safe to re-run: anything that already exists is skipped, never overwritten.
# Needs only gh and standard shell tools (gh has jq built in).
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

PROJECT_TITLE="Phoenix"
PLAN="docs/plan.md"
WEEK1_MILESTONE="Sprint 1"

step() { printf '\n==> %s\n' "$*"; }
ok()   { printf '    created  %s\n' "$*"; }
skip() { printf '    exists   %s\n' "$*"; }
warn() { printf '    WARNING  %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# has_line LIST ITEM: is ITEM exactly one of the lines of LIST? (case-insensitive, as GitHub labels are)
has_line() { grep -qixF -- "$2" <<<"$1"; }

trim() { sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' <<<"$1"; }

# ---------------------------------------------------------------- preflight
step "Checking gh login and repository"
command -v gh >/dev/null || die "gh is not installed: https://cli.github.com"
[ -f "$PLAN" ] || die "$PLAN not found"
REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
OWNER=${REPO%%/*}
NAME=${REPO#*/}
LOGIN=$(gh api user --jq .login)
[ "$LOGIN" = "$OWNER" ] || die "gh is logged in as $LOGIN but $REPO belongs to $OWNER; switch with: gh auth login"
PROJECTS=$(gh project list --owner "$OWNER" --limit 200 --format json \
  --jq '.projects[] | "\(.number)\t\(.title)"') ||
  die "cannot read projects; run: gh auth refresh -s project"
echo "    $REPO as $LOGIN"

# ---------------------------------------------------------------- a) labels
step "Labels"
LABELS=$(gh label list --repo "$REPO" --limit 500 --json name --jq '.[].name')
while read -r label color; do
  if has_line "$LABELS" "$label"; then
    skip "$label"
  else
    gh label create "$label" --repo "$REPO" --color "$color" </dev/null >/dev/null
    ok "$label"
  fi
done <<'LIST'
tier:core b60205
tier:assisted fbca04
tier:scaffold 0e8a16
epic:intake 1d76db
epic:core 1d76db
epic:ai 1d76db
epic:agent 1d76db
epic:hardening 1d76db
epic:scale 1d76db
epic:k8s 1d76db
epic:cloud 1d76db
type:story c5def5
type:bug d73a4a
type:spike d4c5f9
type:chore ededed
P0 b60205
P1 d93f0b
P2 fbca04
P3 c2e0c6
LIST

# ---------------------------------------------------------------- b) milestones
# Due dates are the Sundays in docs/plan.md. If week 1 slips, change both. Noon UTC
# keeps the calendar date the same in GitHub's display.
step "Milestones"
MILESTONES=$(gh api "repos/$REPO/milestones?state=all&per_page=100" --paginate --jq '.[].title')
while read -r number due; do
  title="Sprint $number"
  if has_line "$MILESTONES" "$title"; then
    skip "$title"
  else
    gh api "repos/$REPO/milestones" -f title="$title" -f due_on="${due}T12:00:00Z" </dev/null >/dev/null
    ok "$title (due $due)"
  fi
done <<'LIST'
1 2027-01-03
2 2027-01-10
3 2027-01-17
4 2027-01-24
5 2027-01-31
6 2027-02-07
7 2027-02-14
8 2027-02-21
LIST

# ---------------------------------------------------------------- c) project
step "Project \"$PROJECT_TITLE\""
PROJECT=$(awk -F'\t' -v t="$PROJECT_TITLE" '$2 == t && !found { print $1; found = 1 }' <<<"$PROJECTS")
if [ -n "$PROJECT" ]; then
  skip "project #$PROJECT"
else
  PROJECT=$(gh project create --owner "$OWNER" --title "$PROJECT_TITLE" --format json --jq .number)
  ok "project #$PROJECT"
fi
PROJECT_ID=$(gh project view "$PROJECT" --owner "$OWNER" --format json --jq .id)

# shellcheck disable=SC2016  # $owner and $name are GraphQL variables, not shell ones
LINKED=$(gh api graphql -f owner="$OWNER" -f name="$NAME" -f query='
  query($owner: String!, $name: String!) {
    repository(owner: $owner, name: $name) { projectsV2(first: 100) { nodes { id } } }
  }' --jq '.data.repository.projectsV2.nodes[].id')
if has_line "$LINKED" "$PROJECT_ID"; then
  skip "link to $REPO"
else
  gh project link "$PROJECT" --owner "$OWNER" --repo "$REPO" >/dev/null
  ok "link to $REPO"
fi

step "Project fields"
FIELDS=$(gh project field-list "$PROJECT" --owner "$OWNER" --limit 100 --format json --jq '.fields[].name')

# create_field NAME TYPE [OPTIONS]
create_field() {
  if has_line "$FIELDS" "$1"; then
    skip "$1"
    return
  fi
  if [ $# -eq 3 ]; then
    gh project field-create "$PROJECT" --owner "$OWNER" --name "$1" --data-type "$2" \
      --single-select-options "$3" >/dev/null
  else
    gh project field-create "$PROJECT" --owner "$OWNER" --name "$1" --data-type "$2" >/dev/null
  fi
  ok "$1"
}
create_field Estimate NUMBER
create_field Tier SINGLE_SELECT "Core,Assisted,Scaffold"
create_field Service SINGLE_SELECT \
  "ingestion-gateway,extraction-workers,core,agent-workers,knowledge-indexer,erp-connector,mcp,frontend,platform"

# gh project field-create has no iteration type, so this one goes through GraphQL.
if has_line "$FIELDS" Iteration; then
  skip "Iteration"
else
  iterations=""
  number=1
  for start in 2026-12-28 2027-01-04 2027-01-11 2027-01-18 2027-01-25 2027-02-01 2027-02-08 2027-02-15; do
    iterations="$iterations{title: \"Sprint $number\", startDate: \"$start\", duration: 7} "
    number=$((number + 1))
  done
  # shellcheck disable=SC2016  # $project is a GraphQL variable
  gh api graphql -f project="$PROJECT_ID" -f query='
    mutation($project: ID!) {
      createProjectV2Field(input: {
        projectId: $project, dataType: ITERATION, name: "Iteration",
        iterationConfiguration: { startDate: "2026-12-28", duration: 7, iterations: ['"$iterations"'] }
      }) { projectV2Field { ... on ProjectV2IterationField { id } } }
    }' >/dev/null
  ok "Iteration"
fi

# Every new project has a Status field with GitHub's default options. Replacing options
# clears the values already set on items, so only the untouched defaults are replaced.
STATUS_WANTED="Backlog,Ready,In progress,In review,Done"
STATUS_NOW=$(gh project field-list "$PROJECT" --owner "$OWNER" --limit 100 --format json \
  --jq '.fields[] | select(.name == "Status") | [.options[].name] | join(",")')
case "$STATUS_NOW" in
  "$STATUS_WANTED") skip "Status options" ;;
  "Todo,In Progress,Done")
    STATUS_ID=$(gh project field-list "$PROJECT" --owner "$OWNER" --limit 100 --format json \
      --jq '.fields[] | select(.name == "Status") | .id')
    # shellcheck disable=SC2016  # $field is a GraphQL variable
    gh api graphql -f field="$STATUS_ID" -f query='
      mutation($field: ID!) {
        updateProjectV2Field(input: { fieldId: $field, singleSelectOptions: [
          { name: "Backlog", color: GRAY, description: "Not planned yet" }
          { name: "Ready", color: BLUE, description: "Planned, can be started" }
          { name: "In progress", color: YELLOW, description: "Being worked on" }
          { name: "In review", color: PURPLE, description: "PR open" }
          { name: "Done", color: GREEN, description: "Meets the definition of done" }
        ] }) { projectV2Field { ... on ProjectV2SingleSelectField { id } } }
      }' >/dev/null
    ok "Status options"
    ;;
  *) warn "Status options are \"$STATUS_NOW\"; left alone. Wanted: $STATUS_WANTED" ;;
esac

# ---------------------------------------------------------------- d) week-1 issues
# Tier, estimate, task and "done when" are read from docs/plan.md, so they are not
# copied here. Only the short titles are. Issues are matched on their "W1-NN:" prefix.
short_title() {
  case "$1" in
    W1-01) echo "Run the local stack" ;;
    W1-02) echo "Confirm or overturn the 24 Dec defaults" ;;
    W1-03) echo "Core schema migration" ;;
    W1-04) echo "Invoice-number normaliser" ;;
    W1-05) echo "Insert-or-link for concurrent duplicates" ;;
    W1-06) echo "Transactional outbox and relay" ;;
    W1-07) echo "ingestion-gateway: e-invoice webhook" ;;
    W1-08) echo "ingestion-gateway: IMAP poller" ;;
    W1-09) echo "core-workers: e-invoice consumer" ;;
    W1-10) echo "Trace propagation from Go to Python" ;;
    W1-11) echo "Generator v0" ;;
    W1-12) echo "Sprint 1 review, retro and explanation gate" ;;
    *) die "no short title for $1; add it to short_title()" ;;
  esac
}

step "Week-1 issues"
ROWS=$(grep -E '^\| W1-[0-9]{2} \|' "$PLAN" | tr -d '\r')
[ "$(grep -c . <<<"$ROWS")" -eq 12 ] || die "expected 12 week-1 tasks in $PLAN"
ISSUES=$(gh issue list --repo "$REPO" --state all --limit 1000 --json title,url --jq '.[] | "\(.url)\t\(.title)"')
CHECKBOX=$'\n- [ ] '

while IFS='|' read -r _ id task tier estimate done_when _; do
  id=$(trim "$id")
  url=$(awk -F'\t' -v p="$id:" 'index($2, p) == 1 && !found { print $1; found = 1 }' <<<"$ISSUES")
  if [ -n "$url" ]; then
    skip "$id $url"
  else
    done_when=$(trim "$done_when")
    case "$(trim "$tier")" in
      C) label="tier:core" ;;
      A) label="tier:assisted" ;;
      S) label="tier:scaffold" ;;
      *) label="" ;; # W1-02 and W1-12 are process tasks: the plan gives them no tier
    esac
    body="$(trim "$task")

**Tier:** ${label:-none (process task)}
**Estimate:** $(trim "$estimate")

**Acceptance criteria**
- [ ] ${done_when//; /$CHECKBOX}

From the week 1 table in \`$PLAN\`."
    # ${label:+...} passes --label only when there is one
    url=$(gh issue create --repo "$REPO" --title "$id: $(short_title "$id")" --body "$body" \
      --milestone "$WEEK1_MILESTONE" ${label:+--label "$label"} </dev/null)
    ok "$id $url"
  fi
  # Adding an issue that is already in the project changes nothing, so this also
  # repairs a run that stopped between creating the issue and adding it.
  gh project item-add "$PROJECT" --owner "$OWNER" --url "$url" </dev/null >/dev/null
done <<<"$ROWS"

# ---------------------------------------------------------------- e) protect main
step "Protection for main"
if PROTECTION=$(gh api "repos/$REPO/branches/main/protection" \
  --jq '.required_status_checks.contexts // [] | join(",")' 2>&1); then
  skip "protection (required checks: ${PROTECTION:-none})"
  [ "$PROTECTION" = "ci-ok" ] || warn "expected exactly ci-ok as the required check; fix it in Settings > Branches"
elif grep -q "Branch not protected" <<<"$PROTECTION"; then
  # 0 approvals: a solo developer cannot approve their own PR.
  # enforce_admins: without it the rules would not apply to the owner, the only user.
  gh api --method PUT "repos/$REPO/branches/main/protection" --input - >/dev/null <<'JSON'
{
  "required_status_checks": { "strict": false, "contexts": ["ci-ok"] },
  "enforce_admins": true,
  "required_pull_request_reviews": { "required_approving_review_count": 0 },
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON
  ok "protection (PR required, ci-ok, linear history, 0 approvals)"
else
  printf '%s\n' "$PROTECTION" >&2
  die "could not protect main. A 403 here usually means the plan: on a private repository, protected branches need GitHub Pro. Upgrade or make the repository public, then re-run. Everything above is done."
fi

step "Done. Left to do by hand"
cat <<'TODO'
    - Project views: Sprint board, Backlog by epic, Roadmap (docs/agile.md)
    - Epic parent issues E1 to E8, with the stories as sub-issues
    - Tier, Estimate, Service, Iteration and Status values on the new items
    - Settings > General > Pull Requests: allow squash merging only
TODO
