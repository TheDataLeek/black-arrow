import io
import re

import pytest
from faster_fifo import Queue

from .. import get_args
from ..blackarrow import file_searching_worker, index_worker, print_worker


@pytest.fixture
def results():
    input_queue = Queue()
    index_worker(
        ['sample'],  # directories to look in
        re.compile("a^"), # things to ignore
        re.compile('test'),  # things to search for
        1,  # num workers
        input_queue,  # where to put results
        None,   # depth (not needed)
    )

    vals = []
    while not input_queue.empty():
        vals.append(input_queue.get())
    return vals


def test_not_empty(results):
    assert len(results) != 0


def test_correct_results(results):
    assert (
        len(
            set(results).difference(
                {'sample/tester.txt',
                 'sample/tester2.txt',
                 'EXIT'}
            )
        ) == 0
    )


@pytest.mark.parametrize("flags, expected", [
    ([], [1, 4, 5, 9]),
    (["-C", "0"], [1, 4, 5, 9]),
    (["--context", "1"], [1, 2, 3, 4, 5, 6, 8, 9]),
    (["-C", "2"], list(range(1, 10))),
])
def test_context(tmp_path, flags, expected, capsys, monkeypatch):
    path = tmp_path / "input.txt"
    lines = ["hit", "first", "second", "hit", "hit", "third", "gap", "last", "hit"]
    path.write_text("\n".join(lines))
    args = get_args(["hit", "-p"] + flags)
    files, output, done = Queue(), Queue(), Queue()
    index_worker([str(tmp_path)], re.compile("a^"), re.compile("txt$"), 1, files, None)
    file_searching_worker(0, re.compile(args.regex), None, files, output, args.context)
    monkeypatch.setattr("os.popen", lambda *a: io.StringIO("24 80"))
    print_worker(0, 1, output, done, args.pipe, False, False)
    assert capsys.readouterr().out.splitlines() == [
        f"{path}|{i}|{'hit' if lines[i - 1] == 'hit' else ''}|{lines[i - 1]}|"
        for i in expected
    ]


def test_negative_context(capsys):
    with pytest.raises(SystemExit):
        get_args(["hit", "-C", "-1"])
    assert "--context must be non-negative" in capsys.readouterr().err
