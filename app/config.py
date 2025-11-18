from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    openrouter_apikey: str
    db_user:str
    db_pswd: str
    db_host: str
    db_port: int
    db_ssh_key: str
    ssh_host: str
    ssh_port: int
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

settings = Settings()
