from media_downloader.instance import InstanceLock


def test_second_instance_cannot_overwrite_queue_and_lock_releases_on_close(tmp_path):
    first = InstanceLock(tmp_path / "app.lock")
    second = InstanceLock(tmp_path / "app.lock")
    try:
        assert first.acquire()
        assert not second.acquire()
        first.close()
        assert second.acquire()
    finally:
        if not first.stream.closed:
            first.close()
        second.close()
