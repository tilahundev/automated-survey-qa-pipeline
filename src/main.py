"""Run the whole pipeline: python src/main.py"""
import logging

from sqlalchemy import text

# from analyze import analyze                  # Chapter 6
from config import LOG_FILE, get_engine
from ingest import load_raw, start_run
# from report_generator import make_reports    # Chapter 7
# from validate_qa import validate             # Chapter 5

log = logging.getLogger("pipeline")


def set_status(engine, run_id, status):
    with engine.begin() as db:
        db.execute(text("UPDATE pipeline_runs SET status = :s WHERE run_id = :r"),
                   {"s": status, "r": run_id})


def main():
    LOG_FILE.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()])

    engine = get_engine()
    run_id = start_run(engine)
    try:
        load_raw(engine, run_id)
        # problems = validate(engine, run_id)              # Chapter 5
        # results = analyze(engine, run_id)                # Chapter 6
        # make_reports(run_id, results, problems)          # Chapter 7
        set_status(engine, run_id, "COMPLETED")
        log.info("Run %s COMPLETED", run_id)
    except Exception:
        log.exception("Run %s FAILED", run_id)
        set_status(engine, run_id, "FAILED")
        raise


if __name__ == "__main__":
    main()