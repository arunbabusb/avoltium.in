import os
import site_lock


def test_dry_run_is_always_allowed():
    os.environ.pop("SITE_UNLOCK", None)
    assert site_lock.blocked(False) is False


def test_real_change_is_refused_by_default():
    os.environ.pop("SITE_UNLOCK", None)
    assert site_lock.blocked(True) is True


def test_unlock_allows_one_run():
    os.environ["SITE_UNLOCK"] = "yes"
    assert site_lock.blocked(True) is False
    os.environ.pop("SITE_UNLOCK")


if __name__ == "__main__":
    test_dry_run_is_always_allowed()
    test_real_change_is_refused_by_default()
    test_unlock_allows_one_run()
    print("ok site lock")
