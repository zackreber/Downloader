from yt_dlp_plugins.extractor.threads import ThreadsIE


def test_threads_extractor_accepts_share_and_canonical_links():
    assert ThreadsIE.suitable("https://www.threads.com/share/_qXgiyKvY/")
    assert ThreadsIE.suitable("https://www.threads.com/@user/post/DgRsPgsCeI-")
    assert ThreadsIE.suitable("https://www.threads.net/@user/post/DgRsPgsCeI-")
