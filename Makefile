# make          the package from an empty database; stops while decisions are missing in review/
# make review   load the sources and refresh the conflict lists; decisions already made are kept
# make check    tests, and the extracted tables against other figures of the thesis
# make site     the website in _site/, as GitHub publishes it after a push
PG ?= -h localhost
DB ?= pontaurus
PACKAGE ?= package
export PONTAURUS_DSN ?= host=localhost dbname=$(DB)
PY = uv run python -m

package: review
	$(PY) pontaurus.survey
	$(PY) pontaurus.export $(PACKAGE)

review: load
	$(PY) pontaurus.review

load:
	psql $(PG) -d postgres -Atqc "SELECT 1 FROM pg_database WHERE datname = '$(DB)'" | grep -q 1 || createdb $(PG) $(DB)
	psql $(PG) -d $(DB) -q -v ON_ERROR_STOP=1 -f sql/01_legacy.sql
	$(PY) pontaurus.load

check:
	uv run pytest -q
	$(PY) pontaurus.checks

site:
	$(PY) pontaurus.site _site

.PHONY: package review load check site
