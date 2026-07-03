import os
import json
import sys
import asyncio
from dotenv import load_dotenv
from research_and_analyst.utils.config_loader import load_config
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from research_and_analyst.logger import GLOBAL_LOGGER as log
from research_and_analyst.exception.custom_exception import ResearchAnalystException

class ApiKeyManager:
    def __init__(self):
        load_dotenv()
        self.api_key= ["GOOGLE_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"]
        self.config= load_config()
        self.model_embedding= self.config["embedding_model"]["model_name"]

    def embedding_loader(self):
        embed_model= self.model_embedding
        embed_key= os.getenv ("GEMINI_API_KEY")
        model= GoogleGenerativeAIEmbeddings(model= embed_model, api_key= embed_key)
        result= model.embed_query("My name is Abhishek Agnihotri")

        print (result)

    def load_llm(self):
        llm= self.config["llm"]["groq"]["model_name"]
        llm_key= os.getenv("GROQ_API_KEY")
        llm_model= ChatGroq(model=llm, api_key=llm_key, temperature=0.0, max_retries=2,)
        llm_result= llm_model.invoke("hi, can you tell me whether of Vadodara")
        print(llm_result.content)

if __name__=="__main__":
    api_obj= ApiKeyManager()
    api_obj.load_llm()

# python -m research_and_analyst.utils.model_loader

        
