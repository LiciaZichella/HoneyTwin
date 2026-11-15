import pytest
from honeytwin.trappola.registro import RegistroJSONL

def test_registro_leggi_file_inesistente(tmp_path):
    r = RegistroJSONL(tmp_path / "cartella_finta" / "finto.jsonl")
    eventi = r.leggi()
    assert eventi == []