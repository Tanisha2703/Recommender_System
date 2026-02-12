import pydantic_settings
print(f"Version: {pydantic_settings.__version__}")
print(f"Dir: {dir(pydantic_settings)}")
try:
    from pydantic_settings import DotEnvSettingsSource
    print("DotEnvSettingsSource imported successfully")
except ImportError as e:
    print(f"Import failed: {e}")
