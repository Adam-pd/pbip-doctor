# Rules

Rule metadata is exposed through `pbip-doctor rules`.

Stable rules are intended to be deterministic across supported inputs.
Experimental rules depend on public but version-sensitive PBIR layout,
navigation, or bookmark evidence.

## PBIP001

No valid PBIP or PBIR project found.

## PBIP002

Project reference does not exist.

## PBIP003

JSON syntax error.

## PBIP004

Cache or local settings file detected.

## PBIP005

Local absolute path detected.

## PBIP006

Project path is close to Windows path length limits.

## PBIR001

Page definition missing or unreadable.

## PBIR002

Visual object is outside the page boundary. Experimental.

## PBIR003

Visual objects have large overlap. Experimental.

## PBIR004

Duplicate page name or display name.

## PBIR005

Navigation target page does not exist. Experimental.

## PBIR006

Bookmark target does not exist. Experimental.

## PBIR007

Page sizes are inconsistent. Experimental.

## TMDL001

TMDL file cannot be read.

## TMDL002

Duplicate TMDL table or measure name.

## GIT001

Missing `.gitignore`.

## GIT002

Local cache file may be tracked. Experimental.
