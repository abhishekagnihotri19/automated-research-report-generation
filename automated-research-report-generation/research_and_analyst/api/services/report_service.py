import uuid
import os
from fastapi.responses import FileResponse
from research_and_analyst.utils.model_loader import Model_loader
from research_and_analyst.logger import GLOBAL_LOGGER
from research_and_analyst.exception.custom_exception import ResearchAnalystException
from langgraph.checkpoint.memory import MemorySaver
from research_and_analyst.workflows.report_generator_workflow import AutonomousReportGenerator

_shared_memory= MemorySaver()

class ReportService:
    def __init__(self):
        self.llm= Model_loader().load_llm()
        self.reporter= AutonomousReportGenerator(self.llm)
        self.reporter.memory= _shared_memory
        self.graph= self.reporter.build_graph()
        self.logger = GLOBAL_LOGGER.bind(module= "ReportService")

    def start_report_generation (self, topic:str, max_analysts: int):
        """Trigger the autonomous report pipeline."""

        try:
            thread_id= str(uuid.uuid4())
            thread= {"configurable":{"thread_id":thread_id}}
            self.logger.info ("Startng Report pipeline", topic=topic, thread_id=thread_id, max_analysts=max_analysts)
            for _ in self.graph.stream({"topic": topic, "max_analysts": max_analysts}, config= thread, stream_mode="values"):
                pass  #pass means:do nothing
            # invoke() → when you only need the final result.
            # stream() Execute the entire workflow, but ignore every intermediate output.
            # The underscore _ is a Python convention meaning: "I receive this value, but I intentionally ignore it."
            #The graph still updates:   Memory/checkpoints | State variables | Files (DOCX/PDF) | Database records (if any) | Logs | Only the values yielded by stream() are discarded.
            self.logger.info( "Report pipeline completed successfully", thread_id=thread_id)
            return {"thread_id": thread_id, "message":"Pipeline Initiated Successfully"}
        except Exception as e:
            self.logger.error(f" Pipeline unable to Exceute", error= str(e))
            raise ResearchAnalystException(f"Error in Running Pipeline", e)
        
    def submit_feedback(self, thread_id:str,feedback:str):
        """Update human feedback in graph state."""

        try:
            thread= {"configurable":{"thread_id": thread_id}}
            self.graph.update_state( config=thread, values={"human_analyst_feedback": feedback}, as_node="human_feedback")
            self.logger.info("Feedback updated", thread_id=thread_id)
            for _ in self.graph.stream (None, config=thread, stream_mode= "values"):     #None: "Continue the workflow from the saved checkpoint associated with this thread. I am not providing any new input."
                pass
            return {"message": "Feedback updated successfully"}
        
        except Exception as e:
            self.logger.error("Failed to update feedback", thread_id=thread_id, error=str(e))
            raise ResearchAnalystException ("Failed to update feeback", e)
    
    def get_report_status(self, thread_id: str):
        try:
            thread = {"configurable": {"thread_id":thread_id}}
            state = self.graph.get_state(thread)
            final_report= state.values.get("final_report")
            topic= state.values.get("topic")

            if final_report:
                file_docx= self.reporter.save_report(final_report, topic, "docx")
                file_pdf = self.reporter.save_report(final_report, topic, "pdf")
                return{
                    "status": "completed",
                    "docx_path": file_docx,
                    "pdf_path": file_pdf
                }
            return {"status": "in progress"}
        
        #ChatGPT Suggestions
            #return {
             #   "status": "completed",
              #  "topic": state.values.get("topic"),
              #"docx_path": state.values.get("docx_path"),
               #"pdf_path": state.values.get("pdf_path")}

        except Exception as e:
            self.logger.error("Error fetching report status", error=str(e))     
            raise ResearchAnalystException("Failed to fetch report status", e)
    @staticmethod
    def download_file(file_name:str):
        """Download generated report."""
        report_dir= os.path.join(os.getcwd(), "generated_report")
        for root, dirs, files in os.walk(report_dir):
            if file_name in files:
                return FileResponse(
                    path= os.path.join(root, file_name),
                    filename= file_name,
                    media_type= "application/octet/stream"


                )
        return  {"error": f"File {file_name} not found"}


