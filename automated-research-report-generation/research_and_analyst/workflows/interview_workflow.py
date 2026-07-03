from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, SystemMessage

from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import get_buffer_string
from langgraph.types import Send
from research_and_analyst.schemas.models import InterviewState,Searchquery
from research_and_analyst.prompt_lib.prompt_locator import (ANALYST_ASK_QUESTION, GENERATE_SEARCH_QUERY, GENERATE_ANSWER, WRITE_SECTION,)
from research_and_analyst.logger import GLOBAL_LOGGER
from research_and_analyst.exception.custom_exception import ResearchAnalystException
import uuid

class InterviewGraphBuilder:
     """
    A class responsible for constructing and managing the Interview Graph workflow.
    Handles the process of:
        1. Analyst generating questions.
        2. Performing relevant web search.
        3. Expert generating answers.
        4. Saving the interview transcript.
        5. Writing a summarized report section.
    """

     def __init__(self, llm, tavily_search):
        self.llm= llm
        self.tavily_search= tavily_search
        self.memory= MemorySaver()
        self.logger= GLOBAL_LOGGER.bind(module= "InterviewGraphBuilder")

    # ----------------------------------------------------------------------
    # 🔹 Step 1: Analyst generates question
    # ----------------------------------------------------------------------
     def _generate_question(self, state:InterviewState):
        """
        Generate the first question for the interview based on the analyst's persona.
        This workflow simulate: Analyst  <----->  Expert
      
         # Same LLM : using different prompts.
        │
        ├── Pretend to be Analyst (Asking Question)
        └── Pretend to be Expert (Generating Answer)
        """
        # We Expect: Analyst → asks a question
        analyst= state["analyst"]
        messages = state["messages"]   #This comes from MessagesState.
                                    #class InterviewState(MessagesState) #never defined it explicitly because:inherits it.
        try:
            self.logger.info("Generate Analyst Queston", analyst= analyst.name)
            system_prompt = ANALYST_ASK_QUESTION.render(goal=analyst.persona)
            question= self.llm.invoke([SystemMessage(content=system_prompt)] + messages)
            question.name= "analyst" #An AIMessage has several attributes like content, name, id, response_metadata
            self.logger.info("Expert genereated answer successfully", preview= question.content[:200])
            return {"messages":[question]}
        except Exception as e:
            self.logger.error(f"Error generating expert question", error=str(e))
            raise ResearchAnalystException(f"Error occuring in generating expert question", e)

     def _search_web(self, state:InterviewState):
         
         """
        Generate a structured search query and perform Tavily web search.
        """
         try:
             self.logger.info(f"Generating Search Query from Conversation")
             search_prompt= GENERATE_SEARCH_QUERY.render()
             structured_llm= self.llm.with_structured_output(Searchquery)
              #Now the LLM return an object (query_search) of class Searchquery, defined in models.py
              #class Searchquery, defined in models.py for BaseModel or Pydantic Model for uniform output from LLM
              #Langchain make object internally after invoking steps
             query_search= structured_llm.invoke([SystemMessage(content=search_prompt)] + state["messages"])
             web_query= query_search.search_query #object.field (.search_query defined in Model.py)
             self.logger.info("Performing Tally_web search", query=query_search.search_query)
             search_docs= self.tavily_search.invoke(web_query, max_results=2)
             if not search_docs:
                 self.logger.warning("No Search Result found")
                 return {"context":["[No Search Result found]"]}
             formatted = "\n\n----\n\n".join(
                 [ f'<Document href="{doc.get("url", "#")}"/>\n{doc.get("content", " ")[:500]}\n</Document>'
                    for doc in search_docs]
             )
             self.logger.info("Web search completed", result= len(search_docs))
             return {"context":[formatted]}
         except Exception as e:
            self.logger.error("Error during web search", error=str(e))
            raise ResearchAnalystException("Failed during web search execution", e)
    # ----------------------------------------------------------------------
    # 🔹 Step 3: Expert generates answers
    # ---------------------------------------------------------------------

     def _generate_answer(self, state:InterviewState):
        """
        Use the analyst's context to generate an expert response.
        """
        context= state["context"]
        analyst=state["analyst"]
        messages= state["messages"]
        try:
            self.logger.info("Generating Expert Answer", analyst=analyst.name)
            system_prompt= GENERATE_ANSWER.render(goal=analyst.persona, context=context)
            answer= self.llm.invoke([SystemMessage(content=system_prompt)]+ messages)
            answer.name= "expert"
            self.logger.info("Expert Answer generated Succesully", preview=answer.content[0:200])
            return {"messages":[answer]}
        except Exception as e:
            self.logger.error("Error generating expert answer", error=str(e))
            raise ResearchAnalystException("Failed to generate expert answer", e)
    # ----------------------------------------------------------------------
    # 🔹 Step 4: Save interview transcript
    # ----------------------------------------------------------------------

     def _save_interview(self, state:InterviewState):
         try:
             self.logger.info("Interview Script Saving Process Starts")
             messages=state["messages"]
             script_interview= get_buffer_string(messages)
             self.logger.info("Interview transcript saved", message_count=len(messages))
             return {"interview_script": [script_interview]}
         except Exception as e:
            self.logger.error("Error saving interview transcript", error=str(e))
            raise ResearchAnalystException("Failed to save interview transcript", e)
    # ----------------------------------------------------------------------
    # 🔹 Step 5: Write report section from interview context
    # ----------------------------------------------------------------------
     def _write_section(self, state: InterviewState):
         context = state.get("context",["[No context available]"])
         analyst = state["analyst"]
         try:
             self.logger.info("Generating report Section", analyst= analyst.name)
             system_prompt= WRITE_SECTION.render(focus= analyst.description)
             section_generated= self.llm.invoke(
                 [SystemMessage(content= system_prompt)]+[HumanMessage(content= f"use this source to write your section:{context}")]
             )
             self.logger.info("Report Section Generated Successfully", length=len(section_generated.content))
             return {"sections": [section_generated.content]}
         except Exception as e:
             self.logger.error("Error writing report section", error=str(e))
             raise ResearchAnalystException ("Failed to generate report section", e)
         
    # ----------------------------------------------------------------------
    # 🔹 Build Graph
    # ----------------------------------------------------------------------

     def build(self):
         """
        Construct and compile the LangGraph Interview workflow.
        """
         try:
             self.logger.info("Start Building Graph for InterviewGraphBuilder")
             builder= StateGraph(InterviewState)
             builder.add_node("ask_question", self._generate_question)
             builder.add_node("search_web", self._search_web) # It will generate Context
             builder.add_node("generate_answer", self._generate_answer)
             builder.add_node("save_interview", self._save_interview)
             builder.add_node("write_section", self._write_section)

             builder.add_edge(START, "ask_question")
             builder.add_edge("ask_question", "search_web")
             builder.add_edge("search_web", "generate_answer")
             builder.add_edge ("generate_answer", "save_interview")
             builder.add_edge ("save_interview", "write_section")
             builder.add_edge("write_section", END)

             graph= builder.compile(checkpointer=self.memory)
             self.logger.info("Interview Graph compiled successfully")
             return graph 
      
      
         except Exception as e:
             
             self.logger.error("Error building interview graph", error=str(e))
             raise ResearchAnalystException("Failed to build interview graph workflow", e)
         
# uv run python -m research_and_analyst.workflows.report_generator_workflow
