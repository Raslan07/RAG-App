from helpers.config import get_settings , Settings

class BaseDataModel:
    def __init__(self , dp_client : object):
        self.dp_client = dp_client
        self.app_settings = get_settings()
