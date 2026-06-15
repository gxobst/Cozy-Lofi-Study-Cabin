import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from src.telemetry import telemetry

# Try to import Foundry IQ client, fall back to local search if unavailable
try:
    from src.foundry_iq_client import foundry_iq as azure_foundry_iq
    FOUNDRY_IQ_AVAILABLE = True
except ImportError:
    FOUNDRY_IQ_AVAILABLE = False
    azure_foundry_iq = None


class FoundryIQGrounder:
    """
    Search and retrieve lecture notes using Azure Foundry IQ.
    
    Implements proper Foundry IQ integration per Microsoft documentation:
    https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
    
    Workflow:
    1. Knowledge sources - connections to data stores (Azure Blob, SharePoint, etc.)
    2. Knowledge base - references knowledge sources, configures retrieval
    3. Agent connected to knowledge base
    4. Queries return grounded responses with citations
    """
    
    def __init__(self):
        self.client = azure_foundry_iq
        self.use_cloud = FOUNDRY_IQ_AVAILABLE and azure_foundry_iq is not None
        self.local_grounder = LectureNotesGrounder()
        telemetry.log(f"FoundryIQGrounder initialized: cloud={self.use_cloud}", "FoundryIQ")
    
    def search(self, query: str, limit: int = 3, topic: str = None) -> List[Dict[str, Any]]:
        """
        Search using Foundry IQ with strict topic filtering.
        
        Args:
            query: Search query
            limit: Max results
            topic: Selected topic for STRICT isolation (no cross-topic mixing)
        
        Returns:
            List of grounding results
        """
        results = []
        if self.use_cloud and self.client:
            # Use Azure Foundry IQ - proper cloud-based retrieval
            results = self.client.query(query=query, topic=topic, limit=limit)
            if results:
                telemetry.log(f"FoundryIQ cloud search returned {len(results)} results for topic '{topic}'", "FoundryIQ")
                return results
        
        # Fallback to local search
        if not self.use_cloud:
            telemetry.log("FoundryIQ cloud unavailable, using local fallback", "WARNING")
        else:
            telemetry.log("FoundryIQ cloud query returned no results, using local fallback", "FoundryIQ")
            
        if self.local_grounder:
            return self.local_grounder.search(query, limit, topic)
        return []


class LectureNotesGrounder:
    """Local fallback: Search and retrieve lecture notes from local files."""
    
    def __init__(self, transcript_path: str = None):
        self.chunks = []
        if transcript_path:
            self.transcript_paths = [Path(__file__).parent.parent / transcript_path]
        else:
            data_dir = Path(__file__).parent.parent / "data"
            self.transcript_paths = list(data_dir.glob("topic_*"))
            mit_path = data_dir / "mit_python_synthetic_transcripts.md"
            if mit_path.exists():
                self.transcript_paths.append(mit_path)
        self._load_transcripts()

    def _load_transcripts(self):
        """Load and chunk lecture transcripts from text and binary file formats."""
        for path in self.transcript_paths:
            if not path.exists():
                telemetry.log(f"Transcript file not found: {path}", "WARNING")
                continue

            try:
                ext = path.suffix.lower()
                if ext in {".md", ".txt", ".csv"}:
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()

                    # Split by lecture sections
                    current_lecture = f"{path.stem} - Introduction"
                    for chunk in content.split("\n\n"):
                        chunk_str = chunk.strip()
                        if not chunk_str:
                            continue

                        if chunk_str.startswith("###"):
                            current_lecture = chunk_str.replace("#", "").strip()
                        else:
                            self.chunks.append({
                                "lecture": current_lecture,
                                "text": chunk_str
                            })
                elif ext == ".pptx":
                    from pptx import Presentation
                    prs = Presentation(path)
                    for i, slide in enumerate(prs.slides):
                        slide_texts = []
                        if slide.shapes.title:
                            slide_texts.append(slide.shapes.title.text)
                        for shape in slide.shapes:
                            if hasattr(shape, "text_frame") and shape.text_frame:
                                for paragraph in shape.text_frame.paragraphs:
                                    if paragraph.text.strip():
                                        slide_texts.append(paragraph.text.strip())
                        slide_content = "\n".join(slide_texts)
                        if slide_content:
                            self.chunks.append({
                                "lecture": f"{path.stem} - Slide {i+1}",
                                "text": slide_content
                            })
                elif ext == ".docx":
                    from docx import Document
                    doc = Document(path)
                    current_lecture = f"{path.stem} - Document"
                    current_text = []
                    for paragraph in doc.paragraphs:
                        text = paragraph.text.strip()
                        if not text:
                            continue
                        if paragraph.style.name.startswith("Heading"):
                            if current_text:
                                self.chunks.append({
                                    "lecture": current_lecture,
                                    "text": "\n".join(current_text)
                                })
                                current_text = []
                            current_lecture = f"{path.stem} - {text}"
                        else:
                            current_text.append(text)
                    if current_text:
                        self.chunks.append({
                            "lecture": current_lecture,
                            "text": "\n".join(current_text)
                        })
                elif ext == ".xlsx":
                    import openpyxl
                    wb = openpyxl.load_workbook(path, data_only=True)
                    for sheet_name in wb.sheetnames:
                        ws = wb[sheet_name]
                        rows_text = []
                        for row in ws.iter_rows(values_only=True):
                            row_str = ", ".join(str(cell) for cell in row if cell is not None)
                            if row_str.strip():
                                rows_text.append(row_str)
                        if rows_text:
                            self.chunks.append({
                                "lecture": f"{path.stem} - Sheet {sheet_name}",
                                "text": "\n".join(rows_text)
                            })
            except Exception as e:
                telemetry.log(f"Error loading transcripts from {path.name}: {str(e)}", "ERROR")
        telemetry.log(f"Loaded {len(self.chunks)} grounding chunks", "Grounding")

    def search(self, query: str, limit: int = 3, topic: str = None) -> list[dict]:
        """Search lecture notes by keyword overlap with STRICT topic isolation."""
        if not self.chunks:
            return []

        if topic is not None:
            active_topic = topic.lower()
        else:
            from src.framework import CURRENT_ACTIVE_TOPIC
            active_topic = CURRENT_ACTIVE_TOPIC.lower()
        
        # STRICT topic filtering - NO cross-topic mixing
        filtered_chunks = []
        for chunk in self.chunks:
            lecture_lower = chunk["lecture"].lower()
            topic_matched = False
            
            if "python" in active_topic:
                topic_matched = "python" in lecture_lower or "mit_python" in lecture_lower
            elif "cloud" in active_topic:
                topic_matched = "cloud" in lecture_lower
            elif "compliance" in active_topic:
                topic_matched = ("compliance" in lecture_lower or "hgb" in lecture_lower or 
                                "gaap" in lecture_lower or "bundesbank" in lecture_lower)
            elif "cognitive" in active_topic:
                # STRICT: Only cognitive science content
                topic_matched = ("cognitive" in lecture_lower or "science" in lecture_lower) and \
                               "python" not in lecture_lower and "cloud" not in lecture_lower
            elif "antitrust" in active_topic:
                topic_matched = "antitrust" in lecture_lower
            else:
                # Fallback: check if any word in the active_topic is in the chunk's lecture name
                topic_words = [w for w in re.findall(r"\w+", active_topic) if len(w) > 2]
                topic_matched = any(word in lecture_lower for word in topic_words)

            if topic_matched:
                filtered_chunks.append(chunk)

        if not filtered_chunks:
            return []

        query_words = set(re.findall(r"\w+", query.lower()))
        if not query_words:
            return [{"section": c["lecture"], "text": c["text"], "relevance": 0.0} for c in filtered_chunks[:limit]]

        scored = []
        for chunk in filtered_chunks:
            text_words = re.findall(r"\w+", chunk["text"].lower())
            overlap = len(query_words & set(text_words))
            
            if overlap > 0:
                scored.append({
                    "section": chunk["lecture"],
                    "text": chunk["text"][:200],
                    "relevance": overlap / len(query_words),
                    "topic": topic  # Include topic for verification
                })

        scored.sort(key=lambda x: x["relevance"], reverse=True)
        telemetry.log_mcp_request("search_lecture_notes", {"query": query, "topic": topic}, {"results": len(scored)})
        return scored[:limit]

# Use Foundry IQ grounder (with local fallback)
grounding = FoundryIQGrounder()
