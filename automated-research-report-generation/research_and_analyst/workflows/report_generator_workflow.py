import os
import re
import sys
from datetime import datetime
from typing import Optional
from langgraph.types import Send
from jinja2 import Template
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_community.tools.tavily_search import TavilySearchResults
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from research_and_analyst.schemas.models import (AnalystPerspectives, GeneralAnalystState, ResearchGraphState,)
from research_and_analyst.utils.model_loader import Model_loader
from research_and_analyst.prompt_lib.prompt_locator import (CREATE_ANALYST_PROMPT, INTRO_CONCLUSION_INSTRUCTIONS, REPORT_WRITER_INSTRUCTIONS,)
from research_and_analyst.logger import GLOBAL_LOGGER as log
from research_and_analyst.exception.custom_exception import ResearchAnalystException
from dotenv import load_dotenv
from research_and_analyst.workflows.interview_workflow import InterviewGraphBuilder
from research_and_analyst.logger import GLOBAL_LOGGER
import uuid
import time


class AutonomousReportGenerator:
    def __init__(self, llm):
        load_dotenv()
        self.llm= llm
        self.memory= MemorySaver()
       # self.tavilysearch= os.getenv("TAVILY_SEARCH")
        self.tavilysearch= TavilySearchResults(
            tavily_api_key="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", max_results=2
        )
        self.logger = GLOBAL_LOGGER.bind(module="AutonomousReportGenerator")

    def create_analyst(self, state: GeneralAnalystState):
        """Generate analyst personas based on topic and feedback."""

        topic= state["topic"]
        max_analysts = state["max_analysts"]
        human_analyst_feedback = state.get("human_analyst_feedback", "")
        try:
            self.logger.info("Creating analysts", max_analysts=state.get("max_analysts"), topic=topic)
            structured_llm= self.llm.with_structured_output(AnalystPerspectives)
            system_prompt= CREATE_ANALYST_PROMPT.render(
                topic = topic,
                max_analysts = max_analysts,
                human_analyst_feedback = human_analyst_feedback
            )
            generated_result =structured_llm.invoke([
                SystemMessage(content= system_prompt),
                HumanMessage (content="Generate the set of analysts."),
            ])
            #self.logger.info("Analysts created", count=len(generated_result.analyst_personas))
            self.logger.info("Analyst generation results",
                        requested=max_analysts,
                        generated=len(generated_result.analyst_personas),
                        names=[a.name for a in generated_result.analyst_personas])
            return {"analysts": generated_result.analyst_personas[:max_analysts]}
        except Exception as e:
            self.logger.error("Error creating analysts", error=str(e))
            raise ResearchAnalystException("Failed to create analysts", e)
    def human_feedback(self):
        try:
            self.logger.info("Awaiting for Human feedback")
        except Exception as e:
            self.logger.error("Error during human feeback", error= str(e))
            raise ResearchAnalystException("Human feedback node failed", e)
        
    def write_report(self, state:ResearchGraphState):
        time.sleep(3)
        topic= state.get("topic", "")
        sections= state.get("sections", "")
        try:
            if not sections:
                sections= ["No section generated- verify interview stage"]
            self.logger.info("Writing report", topic=topic)
            system_prompt= REPORT_WRITER_INSTRUCTIONS.render(topic=topic)
            report= self.llm.invoke(
                [SystemMessage(content = system_prompt),
                 HumanMessage(content = "\n\n".join(sections))]
            ) 
            self.logger.info("Report Written Succesfully")
            return {"content": report.content}  # Here "content is coming from ResearchGraphState, and state updated "
                                                # Now report.content: report is output of LLM 
                                                # and from .content method we get actual content of output 
                                                # and leaves Miscellaneous output like metadata of LLM             
        except Exception as e:
            self.logger.error("Error writing main report", error=str(e))
            raise ResearchAnalystException("Failed to write main report", e)
        
    def write_introduction(self, state: ResearchGraphState):
        try:
            topic= state["topic"]
            sections= state["sections"]
            formatted_sections = "\n\n".join([f"{s}" for s in sections])
            self.logger.info("Generating Introduction", topic= topic)
            system_prompt= INTRO_CONCLUSION_INSTRUCTIONS.render(
                topic=topic,
                formatted_str_sections=formatted_sections
            )
            intro= self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content="Write the report intro")
            ])
            return {"introduction": intro.content}
        except Exception as e:
            self.logger.error("Error generating introduction", error= str(e))
            raise ResearchAnalystException("Failed to generate introduction",e )
    def write_conclusion(self, state: ResearchGraphState):
        try:
            topic=state["topic"]
            sections= state["sections"]
            formatted_section= "\n\n".join (f"{s}" for s in sections)
            system_prompt= INTRO_CONCLUSION_INSTRUCTIONS.render(
                topic=topic,
                formatted_str_sections= formatted_section
            )
            self.logger.info("Generating Conclusion")
            conclude= self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content="Write Conclusion")
            ])
            self.logger.info("Conclusion generated", length=len(conclude.content))

            return {"conclusion": conclude.content}
        except Exception as e:
            self.logger.error(f"Error in generaton of Conclusion", error=str(e))
            raise ResearchAnalystException("Faile to generate Conclusion",e)
        
    def finalized_report(self, state: ResearchGraphState):
        try:
            #content= state["content"]
            content = state.get("content", "")
            if content.startswith("##Insight"):
                content = content.removeprefix("##Insight")
            sources = None
            if "##Sources" in content:
                try:
                    content, sources= content.split("\n\n##Sources")

                except:
                    pass
            final_reported= (
                state["introduction"] + "\n\n----\n\n" +
                content + "\n\n----\n\n" +
                state["conclusion"]
            )
            if sources:
                final_reported + "\n\n----\n\n" + sources
            self.logger.info("Finalized Report generated")
            return {"final_report":final_reported }
        except Exception as e:
            self.logger.error("Finalized report got failed", error= str(e))
            raise ResearchAnalystException("Error in Report Finalizing occur", e)
        
    def save_report(self,final_reported:str,topic:str, format:str="docx"):
        try:
            self.logger.info(f"Finalized report Inititalized for Saving", topic=topic, format=format)
            safe_topic=  re.sub(r'[\\/*?:"<>|]', "_", topic)  #Regex Operation, Special character in topic replace with underscore(_)
            timestamp= datetime.now().strftime("%Y%m%d_%H%M%S")
            final_topic_name=  f"{safe_topic.replace(' ', '_')}_{timestamp}" #Modified topic name, replace space from underscore and add current_time
            current_folder= os.path.dirname(__file__)
            parent_folder="../../"
            project_root= os.path.abspath(os.path.join(current_folder,parent_folder))
            root_dir= os.path.join(project_root, "generated_report") #Create one folder:generated_report 

            # Create subfolder for this report
            report_folder= os.path.join(root_dir,final_topic_name)
            os.makedirs(report_folder, exist_ok=True)

            final_path= os.path.join(report_folder, f"{final_topic_name}.{format}")
            if format=="docx":
                self._save_as_docx(final_reported, final_path)
            elif format=="pdf":
                self._save_as_pdf(final_reported, final_path)
            else:
                raise ValueError(f"Invalid format")
            self.logger.info("Report saved successfully", path=final_path)
            return final_path
        except Exception as e:
            self.logger.error("Error saving report", error=str(e))
            raise ResearchAnalystException(f"Error in Saving Files",e)
 
    def _save_as_docx(self, text: str, file_path: str):
        """Helper: save as DOCX."""
        try:
            doc = Document()
            for line in text.split("\n"):
                if line.startswith("# "):
                    doc.add_heading(line[2:], level=1)
                elif line.startswith("## "):
                    doc.add_heading(line[3:], level=2)
                elif line.startswith("### "):
                    doc.add_heading(line[4:], level=3)
                else:
                    doc.add_paragraph(line)
            doc.save(file_path)
        except Exception as e:
            self.logger.error("DOCX save failed", path=file_path, error=str(e))
            raise ResearchAnalystException("Error saving DOCX report", e)

    def _save_as_pdf(self, text: str, file_path: str):
        """Helper: save as PDF with centered text block, wrapping, and clean layout."""
        from textwrap import wrap
        try:
            c = canvas.Canvas(file_path, pagesize=letter)
            width, height = letter

            # Margins and layout control
            left_margin = 80
            right_margin = 80
            usable_width = width - left_margin - right_margin
            top_margin = 70
            bottom_margin = 60
            y = height - top_margin

            # Fonts and styles
            normal_font = "Helvetica"
            bold_font = "Helvetica-Bold"
            line_height = 15

            # Title centered at top
            lines = text.split("\n")
            for raw_line in lines:
                line = raw_line.strip()
                if not line:
                    y -= line_height
                    continue

                # Detect headings
                if line.startswith("# "):
                    font = bold_font
                    size = 16
                    line = line[2:].strip()
                elif line.startswith("## "):
                    font = bold_font
                    size = 13
                    line = line[3:].strip()
                else:
                    font = normal_font
                    size = 11

                # Wrap text for readable width
                c.setFont(font, size)
                wrapped_lines = wrap(line, width=int(usable_width / (size * 0.55)))

                for wline in wrapped_lines:
                    # 🔹 Auto new page if near bottom
                    if y < bottom_margin:
                        c.showPage()
                        c.setFont(font, size)
                        y = height - top_margin

                    # 🔹 Compute centered X position
                    text_width = c.stringWidth(wline, font, size)
                    x = (width - text_width) / 2  # center horizontally

                    c.drawString(x, y, wline)
                    y -= line_height

            # Optional footer with page number
            for page_num in range(1, c.getPageNumber() + 1):
                c.setFont("Helvetica", 9)
                c.drawCentredString(width / 2, 25, f"Page {page_num}")

            c.save()
            self.logger.info("Centered PDF saved successfully", path=file_path)

        except Exception as e:
            self.logger.error("PDF save failed", path=file_path, error=str(e))
            raise ResearchAnalystException("Error saving PDF report", e)
        
    def build_graph(self):
        """Construct the report generation graph."""
        try:
            self.logger.info("Building or Generating report generator graph")
            builder= StateGraph(ResearchGraphState)
            interview_graph= InterviewGraphBuilder(self.llm, self.tavilysearch).build()
            

            def initiate_all_interview(state:ResearchGraphState):
                topic= state.get("topic", "Untitles topic")
                analysts = state.get("analysts", [])
                if not analysts:
                    self.logger.warning(f"No Analyst Found, Interview skipped")
                    return  END
                return [
                    Send(
                        "conduct_interview",
                        {
                            "analyst": analyst,
                            "messages":[HumanMessage(content= f"Lets discuss about {topic}")],
                            "max_num_turns": 1,
                            "context":[],
                            "interview":"",
                            "sections":[]
                        }
                
                    ) for analyst in analysts
                ]
            
            builder.add_node ("create_analyst", self.create_analyst)
            builder.add_node ("human_feedback", self.human_feedback)
            builder.add_node("conduct_interview", interview_graph)
            builder.add_node ("write_report", self.write_report)
            builder.add_node ("write_introduction", self.write_introduction)
            builder.add_node("write_conclusion", self.write_conclusion)
            builder.add_node("finalized_report", self.finalized_report)

            builder.add_edge (START, "create_analyst")
            builder.add_edge ("create_analyst", "human_feedback")
            builder.add_conditional_edges("human_feedback", initiate_all_interview,["conduct_interview", END])

            builder.add_edge("conduct_interview", "write_report")
            builder.add_edge ("conduct_interview", "write_introduction")
            builder.add_edge ("conduct_interview","write_conclusion")
            builder.add_edge (["write_report", "write_introduction", "write_conclusion"], "finalized_report")
            builder.add_edge ("finalized_report", END)

            graph =builder.compile(interrupt_before=["human_feedback"], checkpointer=self.memory)
            self.logger.info(f"Builder graph completed")
            return graph

        except Exception as e:
            self.logger.error (f"Error in Contructing graph", error = str(e))
            raise ResearchAnalystException (f"Error occuring in Buiding Graph", e)
        
if __name__ == "__main__":
    try:
        llm= Model_loader().load_llm()
        reporter= AutonomousReportGenerator(llm=llm)
        graph= reporter.build_graph()

        topic = "Impact of LLMs on the Future of Jobs?"
        thread= {"configurable":{"thread_id" :  str(uuid.uuid4())}}
        reporter.logger.info(f"Starting Report generation pipeline", topic=topic)
        for _ in graph.stream({"topic": topic, "max_analysts":1}, thread, stream_mode= "values"):
            pass

        state= graph.get_state (thread)
        feedback =input(f"Enter Your Feedback or press enter to continue: ").strip()

        graph.update_state (thread, {"human_analyst_feedback": feedback}, as_node= "human_feedback")

        for _ in graph.stream(None, thread, stream_mode= "values"):
            pass
        final_state = graph.get_state(thread)
        final_report= final_state.values.get("final_report")

        if final_report:
            reporter.logger.info("Report generated successfully")
            reporter.save_report(final_report, topic, "docx")
            reporter.save_report(final_report, topic, "pdf")
        else:
            reporter.logger.error("No report content generated")

    except Exception as e:
        GLOBAL_LOGGER.error("Fatal error in main execution", error=str(e))
        raise ResearchAnalystException("Autonomous report generation pipeline failed", e)


# python -m research_and_analyst.workflows.report_generator_workflow
   






        
    
        

        
    

            
        
