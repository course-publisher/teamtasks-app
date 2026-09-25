import csv
import io

from teamtasks.export import write_csv


def test_write_csv_writes_header_and_rows(make_task):
    tasks = [make_task(title="Write the docs", tags=["docs"])]
    out = io.StringIO()

    count = write_csv(tasks, out)

    rows = list(csv.DictReader(io.StringIO(out.getvalue())))
    assert count == 1
    assert rows[0]["title"] == "Write the docs"
    assert rows[0]["tags"] == "docs"
