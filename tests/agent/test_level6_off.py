"""Level 6, "off means off": with control off, nothing from Levels 2 to 5 changes.

Each run below is made again with today's code and compared with the file saved from tag video-05 (see
off_reference.py): the messages sent to the model, the tool definitions, the log events without their times,
and every printed line. These are the slow tests: the Level 5 runs start pytest and git many times.
"""
import json
import os

import pytest

import off_reference as ref


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    yield str(tmp_path_factory.mktemp("off"))
    ref.drop_template()


@pytest.mark.parametrize("label, script, flags", ref.RUNS, ids=[run[0] for run in ref.RUNS])
def test_the_run_equals_the_one_saved_from_video_05(label, script, flags, folder):
    with open(os.path.join(ref.REFERENCE_DIR, label + ".json"), encoding="utf-8") as f:
        saved = json.load(f)
    now = ref.one_run(label, script, flags, folder)
    assert now["exit_code"] == saved["exit_code"]
    assert now["printed"] == saved["printed"], "printed lines differ"
    assert now["asked"] == saved["asked"], "the questions to a person differ"
    assert now["definitions"] == saved["definitions"], "tool definitions differ"
    assert now["requests"] == saved["requests"], "messages sent to the model differ"
    assert now["log"] == saved["log"], "log events differ"
