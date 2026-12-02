from typing import Self 
from .BaseDataModel import BaseDataModel
from .db_schemes import Project
from .enums.DatabaseEnum import DatabaseEnum
from motor.motor_asyncio import AsyncIOMotorDatabase
class ProjectDataModel(BaseDataModel):
    def __init__(self, dp_client: AsyncIOMotorDatabase) -> None:
        super().__init__(dp_client=dp_client)
        self.collection = self.dp_client[DatabaseEnum.COLLECTION_PROJECT_NAME.value]


    @classmethod
    async def create_instance(cls , dp_client: AsyncIOMotorDatabase) -> Self:
        instance = cls(dp_client)
        await instance.init_colllection()
        return instance


    async def init_colllection(self):
        all_collections = await self.dp_client.list_collection_names()
        if DatabaseEnum.COLLECTION_PROJECT_NAME.value not in all_collections:
            self.collection = self.dp_client[DatabaseEnum.COLLECTION_PROJECT_NAME.value]
            indexes = Project.get_indexes()
            for index in indexes:
                await self.collection.create_index(
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )


# Old (Pydantic v1 - deprecated)
# result = project.dict()

# New (Pydantic v2)
# result = project.model_dump()

    async def create_project(self, project : Project ):
        result = await self.collection.insert_one(project.model_dump(by_alias =True , exclude_unset=True))
        project.id = result.inserted_id
        return project

    async def get_project_or_create_one(self,project_id:str):
        record = await self.collection.find_one({
            "project_id":project_id
        })
        if record is None:
            project = Project.model_validate({"project_id": project_id})
            project = await self.create_project(project=project)
            return project

        return Project(**record)

    async def get_all_projects(self , page:int =1 , page_size:int = 1):
        # count total number of documents
        total_document = await self.collection.count_documents({})

        # calculate total number of pages
        total_pages = total_document // page_size
        if total_document % page_size > 0:
            total_pages+=1

        cursor = self.collection.find().skip((page-1)* page_size).limit(page_size)   
        projects = []
        async for document in cursor:
            projects.append(
                Project(**document)
            )
        return projects, total_pages