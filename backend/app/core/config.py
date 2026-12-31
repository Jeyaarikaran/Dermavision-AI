class Settings:
    PROJECT_NAME: str = "DermaVision AI"
    API_V1_STR: str = "/api/v1"
    CORS_ORIGINS: list = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    UPLOAD_MAX_SIZE_MB: int = 15
    CLASSES: list = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]

settings = Settings()
