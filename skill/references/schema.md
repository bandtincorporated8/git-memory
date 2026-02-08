# git-memory Database Schema

## Tables

### commits
Primary knowledge source. Imported from `git log`.

| Column | Type | Description |
|--------|------|-------------|
| hash | TEXT PK | Full commit SHA |
| short_hash | TEXT | 7-char short hash |
| message | TEXT | Commit message |
| category | TEXT | feat/fix/docs/refactor/chore/other |
| date | TEXT | ISO 8601 timestamp |
| author | TEXT | Commit author name |
| repo | TEXT | Repository name |
| files_changed | TEXT | JSON array of file paths |
| insertions | INT | Lines added |
| deletions | INT | Lines removed |

### features
Auto-extracted from `feat:` conventional commits.

| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Auto-increment |
| name | TEXT UNIQUE | Feature name (from commit msg) |
| description | TEXT | Full commit message |
| commit_hash | TEXT | Short hash reference |
| file_paths | TEXT | JSON array from commit |
| status | TEXT | active/deprecated/planned |
| implemented_date | TEXT | YYYY-MM-DD |

### decisions
Human-recorded architectural/project decisions.

| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Auto-increment |
| date | TEXT | YYYY-MM-DD |
| decision | TEXT | What was decided |
| context | TEXT | Why / background |
| category | TEXT | general/architecture/policy/tooling |
| importance | TEXT | normal/high/critical |
| source | TEXT | manual/imported |

### anti_patterns
Things NOT to do. Mistakes that should never be repeated.

| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Auto-increment |
| description | TEXT | What went wrong |
| incident_date | TEXT | When it happened |
| prevention_rule | TEXT | How to prevent it |
| severity | TEXT | low/medium/high/critical |

### files
Source files with auto-inferred purposes.

| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Auto-increment |
| path | TEXT UNIQUE | Absolute file path |
| purpose | TEXT | Inferred from docstrings |
| repo | TEXT | Repository name |
| related_features | TEXT | JSON array of feature names |

### Cross-reference tables
- **file_features**: Links files ↔ features (with confidence score)
- **file_anti_patterns**: Links files ↔ anti-patterns

### Metadata tables
- **sync_meta**: Last sync timestamp
- **project_meta**: Project name, root path, init date
- **search_idf**: BM25 term frequencies
- **queries**: Search query log (for usage analytics)
