.PHONY: test examples doctor claims verify clean

test:
	python -m unittest discover -s tests -q

examples:
	python scripts/run_examples.py

doctor:
	python -m contextdebt doctor

claims:
	python tools/check_claims.py

verify:
	python scripts/verify_all.py

clean:
	rm -rf .pytest_cache
