"""Pengaturan bersama untuk semua tes."""

import pytest

import dokumen


@pytest.fixture(autouse=True)
def cache_vektor_di_folder_sementara(monkeypatch, tmp_path):
    """Tes memakai embedding palsu. Hasilnya tidak boleh tersimpan di .cache milik aplikasi asli."""
    monkeypatch.setattr(dokumen, "FILE_VEKTOR", tmp_path / "vektor.json")
    monkeypatch.setattr(dokumen, "FILE_SIDIK", tmp_path / "vektor.sidik")
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", None)  # skor embedding palsu tidak berarti
    dokumen.buat_vector_store.cache_clear()
    yield
    dokumen.buat_vector_store.cache_clear()
