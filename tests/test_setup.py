"""Checks that the libraries are installed. Replace it with your own tests in this folder."""


def test_libraries_are_installed():
    import fastapi
    import pandas
    import sklearn

    assert fastapi and pandas and sklearn
