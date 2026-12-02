from .BaseDataModel import BaseDataModel
from .db_schemes import Asset
from .enums.DatabaseEnum import DatabaseEnum
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Self 
from bson import ObjectId
class AssetDataModel(BaseDataModel):
    def __init__(self, dp_client: AsyncIOMotorDatabase) -> None:
            super().__init__(dp_client=dp_client)
            self.collection = self.dp_client[DatabaseEnum.COLLECTION_ASSET_NAME.value]

    @classmethod
    async def create_instance(cls , dp_client: AsyncIOMotorDatabase) -> Self:
        instance = cls(dp_client)
        await instance.init_colllection()
        return instance

    async def init_colllection(self):
            all_collections = await self.dp_client.list_collection_names()
            if DatabaseEnum.COLLECTION_ASSET_NAME.value not in all_collections:
                self.collection = self.dp_client[DatabaseEnum.COLLECTION_ASSET_NAME.value]
                indexes = Asset.get_indexes()
                for index in indexes:
                    await self.collection.create_index(
                        index["key"],
                        name=index["name"],
                        unique=index["unique"]
                    )

    async def create_asset(self , asset:Asset) :
            result = await self.collection.insert_one(asset.model_dump(by_alias=True , exclude_unset =True))
            asset.id = result.inserted_id
            return asset

    async def get_all_project_assets(self , asset_project_id:str):
            
            return self.collection.find({
                "asset_project_id":ObjectId(asset_project_id) if isinstance(asset_project_id , str) else asset_project_id
            }).to_list(length=None)