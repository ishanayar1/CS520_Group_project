# RQ1 Manual Validation

## Purpose

We want to check whether our automated PR classifications
match the actual file changes in the original GitHub PRs.

## Sample

- Full dataset: 5,974 unique eligible PRs
- Sample: 100 PRs
- 50 Spec + Code and 50 Spec Only
- Random seed: 42
- 66 unique repositories

Both reviewers will independently review the same PRs
without looking at the automated labels or each other's
answers.

## Review Process

For each PR:

1. Open the pr_url in the CSV.
2. Check whether the GitHub PR is accessible.
3. Review the Files changed tab.
4. Identify whether a specification file was changed.
5. Identify whether source code outside the corresponding
   SDD tool's specification directory was changed.
6. Record the manual classification.
7. Record file paths as evidence and any relevant notes.

Review the net PR changes, not individual commits.
Added, modified, removed and renamed files should be
considered. Record ambiguous rename cases in the notes.

## Specification Files

Look for spec.md or specs.md files associated with the
SDD tool, including uppercase filename variants.

Do not automatically count every Markdown file as a
specification. Files such as README.md, tasks.md and
plan.md are not sufficient evidence by themselves.

## Specification Directories

The following patterns were observed in the dataset
for the four tools represented in our sample:

- OpenSpec: openspec/
- Spec Kit: specs/ and .specify/
- MoAI: .moai/
- Claude Code: .claude/

These directories may also occur within nested paths.

These patterns were inferred from the dataset rather
than obtained from the original classification scripts.
Mark ambiguous cases as Unclear.

## Source Code

The following extensions were observed as source code
in the full dataset:

ts, go, py, rs, tsx, cs, java, js, sh, swift,
ex, kt, svelte, dart, vue, html, hpp, css, exs,
cpp, sql, h, scala, php, jsx, scss, cc, rb, c,
lua, m, r, clj, mm, pl

Code files inside the corresponding specification
directory do not count toward code co-change.

Test files and scripts outside the specification
directory count if they meet the source-code criteria.

Documentation, images and configuration files do not
count as code unless they meet the code criteria above.

## Classification

Spec + Code:
At least one specification file and at least one code
file outside the corresponding specification directory.

Spec Only:
At least one specification file but no code files
outside the corresponding specification directory.
Other non-code files may also be changed.

Ineligible:
No specification file was changed.

Unclear:
The PR cannot be accessed, the changeset is incomplete,
or there is insufficient evidence to classify it.

## CSV Values

accessible: Yes, No, Partial
spec_present: Yes, No, Unclear
code_outside_specdir: Yes, No, Unclear
manual_classification: Spec + Code, Spec Only,
                       Ineligible, Unclear

spec_file_evidence: Relevant specification file paths
code_file_evidence: Relevant source-code file paths
review_date: YYYY-MM-DD
notes: Ambiguities, inaccessible files or explanations

Do not mark code as absent unless the complete changed
file list has been reviewed.

## After Reviewing

We will compare our independent classifications,
calculate percentage agreement and Cohen's kappa,
and discuss any disagreements.

After reaching a consensus, we will compare our manual
classifications with the automated labels.

Inaccessible and unresolved cases will be reported
separately rather than silently removed or replaced.

## Limitations

The sample is balanced by automated classification,
not by SDD tool or repository.

The sample covers four of the ten SDD tools in the
full dataset.

The exact original classification algorithm was not
available, so the manual review criteria are based on
the official documentation and observed file patterns.

GitHub PRs may have changed since the July 2026
dataset snapshot.
