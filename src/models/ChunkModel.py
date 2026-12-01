from .BaseDataModel import BaseDataModel
from .db_schemes import DataChunk
from .enums.DatabaseEnum import DatabaseEnum
from bson.objectid import ObjectId
from typing import Any , cast
from pymongo import InsertOne
class ChunkModel(BaseDataModel):
    def __init__(self, dp_client: Any):
        super().__init__(dp_client=dp_client)
        self.collection = cast(Any, self.dp_client)[DatabaseEnum.COLLECTION_CHUNK_NAME.value]


    @classmethod
    async def create_instance(cls , dp_client: Any):
            instance = cls(dp_client)
            await instance.init_colllection()
            return instance
    

    async def init_colllection(self):
            all_collections = await cast(Any, self.dp_client).list_collection_names()
            if DatabaseEnum.COLLECTION_CHUNK_NAME.value not in all_collections:
                        self.collection = cast(Any, self.dp_client)[DatabaseEnum.COLLECTION_CHUNK_NAME.value]
                        indexes = DataChunk.get_indexes()
                        for index in indexes:
                            await self.collection.create_index(
                                index["key"],
                                name=index["name"],
                                unique=index["unique"]
                            )

    async def create_chunk(self , chunk :DataChunk):
        result = await self.collection.insert_one(chunk.model_dump(by_alias =True , exclude_unset=True))
        chunk.id = result.inserted_id
        return chunk

    async def get_chunk(self , chunk_id :str):
        result = await self.collection.find_one({
            "_id":ObjectId(chunk_id)
        })

        if result is None:
            return None


        return DataChunk(**result)   

    """Bulk write"""


    async def insert_many_chunk(self , chunks:list , batch_size : int = 100):

        for i in range(0 , len(chunks) , batch_size):
            batch = chunks[i:i+batch_size]

            operations = [
                InsertOne(chunk.model_dump(by_alias =True , exclude_unset=True))
                for chunk in batch
            ]

            await self.collection.bulk_write(operations)


        return len(chunks)

    async def delete_chunks_by_project_id(self , project_id : ObjectId):
        result = await self.collection.delete_many({
            "chunk_project_id" : project_id
        })
        return result.deleted_count