from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Test App"

    class Config:
        env_file = ".env"

try:
    settings = Settings()
    print("Settings initialized successfully")
    print(settings.app_name)
except Exception as e:
    print(f"Error initializing settings: {e}")
    import traceback
    traceback.print_exc()
