from helpers.config import get_settings , Settings
from motor.motor_asyncio import AsyncIOMotorDatabase

class BaseDataModel:
    def __init__(self , dp_client : AsyncIOMotorDatabase) -> None:
        self.dp_client = dp_client
        self.app_settings = get_settings()
