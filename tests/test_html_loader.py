from app.ingestion.loader import load_file


def test_load_html_extracts_visible_text_and_skips_scripts(tmp_path):
    path = tmp_path / "help.html"
    path.write_text("<html><title>Help</title><body><h1>Refunds</h1><p>Refunds take 5 days.</p><script>steal secrets</script></body></html>")
    documents = load_file(path)
    assert len(documents) == 1
    assert "Refunds" in documents[0].content
    assert "5 days" in documents[0].content
    assert "steal secrets" not in documents[0].content
