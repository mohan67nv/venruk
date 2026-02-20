def test_f10_dead_code_removed():
    import venruk.intelligence.reachability_analyzer as ra
    assert not hasattr(ra, "_count_paths_available"), "RED: _count_paths_available still exists"
