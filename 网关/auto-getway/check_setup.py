#!/usr/bin/env python3
"""
Check if everything is set up correctly
"""
import sys
import importlib.util


def check_module(module_name):
    """Check if a module can be imported"""
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        return False, f"{module_name} not found"
    return True, f"{module_name} OK"


def main():
    print("🔍 Checking LVGL Gateway Setup...")
    print("-" * 40)

    # Check Python version
    print(f"Python: {sys.version}")

    # Check required modules
    modules = [
        ("flask", "Flask"),
        ("flask_cors", "Flask-CORS"),
        ("serial", "PySerial"),
        ("requests", "Requests")
    ]

    all_ok = True
    for module_name, display_name in modules:
        ok, message = check_module(module_name)
        status = "✅" if ok else "❌"
        print(f"{status} {display_name}: {message}")
        if not ok:
            all_ok = False

    print("-" * 40)

    if all_ok:
        print("✅ All checks passed!")
        print("\nTo start the server:")
        print("  python api_server.py")
        print("\nThen open: http://localhost:5000")
    else:
        print("❌ Some checks failed")
        print("\nInstall missing packages:")
        print("  pip install Flask flask-cors pyserial requests")


if __name__ == "__main__":
    main()