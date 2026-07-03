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
    """
    Loads and manages all environment-based API keys.
    """
    def __init__(self):
        load_dotenv()
        self.api_keys={"GOOGLE_API_KEY": os.getenv("GOOGLE_API_KEY"),
                       "GROQ_API_KEY": os.getenv("GROQ_API_KEY"),
                       "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY")}
        log.info("Initializing API_keys from Enviroments")

        for key, val in self.api_keys.items():
            if val:
                log.info(f"{key} loaded successfully")
            else:
                log.warning(f"{key} is missing from Enviroment variable")

    def get_value_of_Key(self, key:str):
        return self.api_keys.get(key)
    
class Model_loader:
    def __init__(self):
        try:
            self.api_manager= ApiKeyManager()
            self.config= load_config()
            self.get_value= self.api_manager.get_value_of_Key
            self.llm= self.load_llm() #Will defined the method later under this class, but output or return of function,  store and inititlaize here
            log.info("Configuration_yaml loaded successfully")
        except Exception as e:
            log.error("Error initiallizing model loader", error= str(e))
            raise ResearchAnalystException("Failed to initialize ModelLoader", sys)

        log.info("Model_loader is Initiallizng")

    def load_embedding(self):

        log.info("Embedding Model Initialliazing")

        embed_model= self.config["embedding_model"]["model_name"]
        embed_loaded= GoogleGenerativeAIEmbeddings(model=embed_model, api_key= self.get_value("GEMINI_API_KEY"))
        # result= embed_load.embed_query("Who are you")
        # print (result)
        log.info ("Embedding model loaded and working fine")
        return embed_loaded
    
    def load_llm (self):
        try:
            llm_block= self.config["llm"]
            provider_key= os.getenv("LLM_PROVIDER", "groq")
            if provider_key not in llm_block:
                log.error("LLM Provider not found in Configuration", provider= provider_key)
                raise ValueError(f"LLM Provider'{provider_key}' not found in configuration")
            llm_config= llm_block[provider_key]
            provider= llm_config.get("provider")
            model_name=llm_config.get("model_name")
            temperature= llm_config.get("temperature", 0.2)
            max_tokens = llm_config.get("max_output_tokens", 512)

            log.info("LLM Loading", provider= provider,model= model_name)

            if provider=="google":
                llm= ChatGoogleGenerativeAI(model=model_name, temperature=temperature, google_api_key=self.api_manager.get_value_of_Key("GEMINI_API_KEY"))
                return llm
            elif provider=="groq":
                llm_groq=ChatGroq(model=model_name, temperature=temperature, 
                             groq_api_key=self.api_manager.get_value_of_Key("GROQ_API_KEY"), max_tokens = max_tokens)
                return llm_groq
        except:
            pass

        
    def run_llm(self):
        llm =self.llm
        query= llm.invoke("Hi, Famous in Vadodara?")
        result= query
        print(result.content)
    


if __name__=="__main__":
    obj_model_loader= Model_loader()
    obj_model_loader.load_embedding()
    obj_model_loader.run_llm()
# python -m research_and_analyst.utils.model_loader
                       