from media_downloader.binaries import portable_binary_path


def test_chocolatey_aria2_launcher_is_resolved_before_packaging(tmp_path, monkeypatch):
    installation = tmp_path / "chocolatey"
    shim = installation / "bin" / "aria2c.exe"
    native = installation / "lib" / "aria2" / "tools" / "aria2-build" / "aria2c.exe"
    for path in (shim, native):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture executable")
    monkeypatch.setenv("ChocolateyInstall", str(installation))
    assert portable_binary_path(shim) == native


def test_regular_aria2_executable_is_kept(tmp_path, monkeypatch):
    executable = tmp_path / "portable" / "aria2c.exe"
    monkeypatch.setenv("ChocolateyInstall", str(tmp_path / "chocolatey"))
    assert portable_binary_path(executable) == executable
