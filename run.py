from flakytest_xray.main import main

if __name__ == "__main__":
    import sys
    sys.argv = [
        "run.py",
        "--junit", "demo-junit.xml",
        "--ai",
        "--github"
    ]
    main()