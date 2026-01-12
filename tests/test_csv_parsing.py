import pytest
from argparse import Namespace

from lucidriver.custom_io import (
    parse_engine_name,
    load_jobs_from_csv,
    load_jobs,
)
from lucidriver.custom_io import job_from_args


# ---lucidriver.custom_typesme ---

def test_parse_engine_name_accepts_sf():
    assert parse_engine_name("sf", field="white", names=["sf", "lc0"]) == "sf"


def test_parse_engine_name_accepts_lc0():
    assert parse_engine_name("lc0", field="black", names=["sf", "lc0"]) == "lc0"


def test_parse_engine_name_strips_whitespace():
    assert parse_engine_name("  sf  ", field="white", names=["sf", "lc0"]) == "sf"


def test_parse_engine_name_rejects_invalid():
    with pytest.raises(ValueError, match="Invalid engine name"):
        parse_engine_name("stockfish", field="white", names=["sf", "lc0"])


# --- load_jobs_from_csv ---

def test_load_jobs_from_csv_single_row(tmp_path):
    csv_file = tmp_path / "jobs.csv"
    csv_file.write_text(
        "fen,white,black,white_depth,white_nodes,black_depth,black_nodes\n"
        "startpos,sf,lc0,8,,,\n"
    )

    jobs = load_jobs_from_csv(csv_file, names=["sf", "lc0"])

    assert len(jobs) == 1
    job = jobs[0]

    assert job["fen"] == "startpos"
    assert job["white"] == "sf"
    assert job["black"] == "lc0"
    assert job["white_depth"] == 8
    assert job["white_nodes"] is None
    assert job["black_depth"] is None
    assert job["black_nodes"] is None


def test_load_jobs_from_csv_multiple_rows(tmp_path):
    csv_file = tmp_path / "jobs.csv"
    csv_file.write_text(
        "fen,white,black,white_depth,white_nodes,black_depth,black_nodes\n"
        "startpos,sf,lc0,8,,,\n"
        "startpos,lc0,sf,,,8,\n"
    )

    jobs = load_jobs_from_csv(csv_file, names=["sf", "lc0"])

    assert len(jobs) == 2

    job = jobs[0]
    assert job["fen"] == "startpos"
    assert job["white"] == "sf"
    assert job["black"] == "lc0"
    assert job["white_depth"] == 8
    assert job["white_nodes"] is None
    assert job["black_depth"] is None
    assert job["black_nodes"] is None

    job = jobs[1]
    assert job["fen"] == "startpos"
    assert job["white"] == "lc0"
    assert job["black"] == "sf"
    assert job["white_depth"] is None
    assert job["white_nodes"] is None
    assert job["black_depth"] == 8
    assert job["black_nodes"] is None

def test_load_jobs_from_csv_missing_white_column(tmp_path):
    csv_file = tmp_path / "jobs.csv"
    csv_file.write_text(
        "fen,black\n"
        "startpos,lc0\n"
    )

    with pytest.raises(ValueError, match="white"):
        load_jobs_from_csv(csv_file, names=["sf", "lc0"])

def test_load_jobs_from_csv_missing_black_column(tmp_path):
    csv_file = tmp_path / "jobs.csv"
    csv_file.write_text(
        "fen,white\n"
        "startpos,lc0\n"
    )

    with pytest.raises(ValueError, match="black"):
        load_jobs_from_csv(csv_file, names=["sf", "lc0"])

def test_load_jobs_from_csv_ignores_extra_columns(tmp_path):
    csv_file = tmp_path / "jobs.csv"
    csv_file.write_text(
        "fen,white,black,foo,bar\n"
        "startpos,sf,lc0,123,xyz\n"
    )

    jobs = load_jobs_from_csv(csv_file, names=["sf", "lc0"])

    job = jobs[0]
    assert "foo" not in job
    assert "bar" not in job


# --- job_from_args ---

def test_job_from_args_minimal():
    args = Namespace(
        fen="startpos",
        white="sf",
        black="lc0",
        white_depth=4,
        white_nodes=None,
        black_depth=None,
        black_nodes=1000,
        csv=None,
    )

    job = job_from_args(args, names=["sf", "lc0"])

    assert job["fen"] == "startpos"
    assert job["white"] == "sf"
    assert job["black"] == "lc0"
    assert job["white_depth"] == 4
    assert job["black_nodes"] == 1000


# --- load_jobs ---

def test_load_jobs_uses_csv_when_provided(monkeypatch):
    fake_jobs = [{"white": "sf", "black": "lc0"}]

    def fake_csv_loader(path, names):
        return fake_jobs

    monkeypatch.setattr(
        "lucidriver.custom_io.load_jobs_from_csv",
        fake_csv_loader,
    )

    args = Namespace(csv="jobs.csv")

    jobs = load_jobs(args, names=["sf", "lc0"])

    assert jobs is fake_jobs


def test_load_jobs_uses_cli_when_no_csv(monkeypatch):
    fake_job = {"white": "sf", "black": "lc0"}

    def fake_job_from_args(args, names):
        return fake_job

    monkeypatch.setattr(
        "lucidriver.custom_io.job_from_args",
        fake_job_from_args,
    )

    args = Namespace(csv=None)

    jobs = load_jobs(args, names=["sf", "lc0"])

    assert jobs == [fake_job]

