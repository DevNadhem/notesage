from notesage.service import (
    NoteSageError,
    build_index_from_uploads,
    load_saved_index,
    save_index,
)

import numpy as np
import pytest

from notesage.service import NoteSageError, build_index_from_uploads


class FakeEmbedder:
    def embed_texts(self, texts):
        vectors = np.array([[len(t), 1.0, 2.0] for t in texts], dtype="float32")
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def test_no_files_raises():
    with pytest.raises(NoteSageError):
        build_index_from_uploads([], FakeEmbedder())


def test_builds_index_from_text_upload():
    index, skipped = build_index_from_uploads(
        [("notes.txt", b"hello world " * 20)], FakeEmbedder()
    )
    assert len(index) >= 1
    assert skipped == []


def test_unsupported_file_is_skipped_but_others_used():
    index, skipped = build_index_from_uploads(
        [("notes.txt", b"some text here"), ("data.csv", b"a,b")], FakeEmbedder()
    )
    assert len(index) == 1
    assert any("data.csv" in s for s in skipped)


def test_only_unreadable_files_raise():
    with pytest.raises(NoteSageError):
        build_index_from_uploads([("empty.txt", b"   ")], FakeEmbedder())


def test_corrupt_pdf_is_skipped():
    index, skipped = build_index_from_uploads(
        [("good.txt", b"valid notes"), ("bad.pdf", b"not a real pdf")], FakeEmbedder()
    )
    assert len(index) == 1
    assert any("bad.pdf" in s for s in skipped)


def test_oversized_file_is_skipped(monkeypatch):
    monkeypatch.setattr("notesage.service.MAX_FILE_MB", 0)
    with pytest.raises(NoteSageError, match="larger than"):
        build_index_from_uploads([("big.txt", b"some text")], FakeEmbedder())

def test_save_and_load_round_trip(tmp_path):
    index, _ = build_index_from_uploads([("a.txt", b"hello notes " * 10)], FakeEmbedder())
    save_index(index, tmp_path / "idx")
    loaded = load_saved_index(tmp_path / "idx")
    assert loaded is not None
    assert len(loaded) == len(index)


def test_load_saved_index_returns_none_when_missing(tmp_path):
    assert load_saved_index(tmp_path / "nothing") is None


def test_load_saved_index_returns_none_when_corrupt(tmp_path):
    index, _ = build_index_from_uploads([("a.txt", b"hello notes " * 10)], FakeEmbedder())
    save_index(index, tmp_path)
    (tmp_path / "index.faiss").write_bytes(b"garbage")
    assert load_saved_index(tmp_path) is None