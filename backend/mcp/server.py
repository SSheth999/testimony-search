import sys
from pathlib import Path

# Add project root to path when run as subprocess
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from fastmcp import FastMCP
from backend.tools.semantic_search import semantic_search as _semantic_search
from backend.tools.get_hearing import get_hearing as _get_hearing
from backend.tools.get_speaker_testimony import get_speaker_testimony as _get_speaker_testimony
from backend.tools.get_related_hearings import get_related_hearings as _get_related_hearings
from backend.tools.compare_speakers import compare_speakers as _compare_speakers
from backend.tools.timeline import timeline as _timeline
from backend.tools.list_speakers import list_speakers as _list_speakers
from backend.tools.extract_quotes import extract_quotes as _extract_quotes
from backend.tools.fact_check import fact_check as _fact_check
from backend.tools.get_hearing_text import get_hearing_text as _get_hearing_text
from backend.tools.get_chunks_by_hearing import get_chunks_by_hearing as _get_chunks_by_hearing
from backend.tools.get_legislation_mentioned import get_legislation_mentioned as _get_legislation_mentioned
from backend.tools.get_all_speakers import get_all_speakers as _get_all_speakers

mcp = FastMCP("Testimony Search")


@mcp.tool()
def semantic_search(query: str, filters: dict = None, top_k: int = 10) -> list[dict]:
    """
    Search congressional hearing transcripts using semantic similarity.
    
    This tool searches through a vector database of U.S. Congressional hearing
    transcripts that have been chunked and embedded. It uses semantic similarity
    to find testimony segments that are conceptually related to your query,
    even if they don't contain the exact words you searched for.
    
    The database contains hearings from both the House of Representatives and
    the Senate, with each chunk representing a segment of testimony from a
    specific speaker during a hearing.
    
    Args:
        query: A natural language search query describing what you're looking for.
               This can be a topic, policy area, specific legislation, or any
               concept discussed in congressional hearings.
               
               Examples:
               - "Section 230 liability protections for social media companies"
               - "climate change impact on agriculture"
               - "border security and immigration enforcement"
               - "cryptocurrency regulation and consumer protection"
               - "AI safety and algorithmic accountability"
               - "pharmaceutical drug pricing reform"
               
        filters: Optional dictionary of Pinecone metadata filters to narrow results.
                 Supported filter fields:
                 - "chamber": Filter by congressional chamber ("House" or "Senate")
                 - "speaker_name": Filter by speaker name (exact match)
                 - "hearing_id": Filter by specific hearing database ID
                 
                 Filter syntax follows Pinecone's metadata filtering:
                 - Exact match: {"chamber": "Senate"}
                 - Multiple conditions: {"chamber": "House", "speaker_name": "John Smith"}
                 
                 Pass None or omit to search all hearings without filtering.
                 
        top_k: Maximum number of results to return. Default is 10.
               Higher values return more results but may include less relevant matches.
               Recommended range: 5-50. Maximum practical limit: 100.
    
    Returns:
        A list of dictionaries, each representing a matching testimony chunk.
        Results are ordered by relevance score (highest first).
        
        Each dictionary contains:
        - "chamber" (str): Congressional chamber - "House" or "Senate"
        - "hearing_date" (str): Date the hearing was held (ISO format)
        - "hearing_title" (str): Full official title of the hearing
        - "speaker_name" (str): Name of the person who spoke this testimony
        - "speaker_role" (str): Role or title of the speaker (e.g., "Witness",
          "Chairman", "Ranking Member", or their official position)
        - "text" (str): The actual testimony text content of this chunk
        - "score" (float): Semantic similarity score between 0 and 1, where
          1.0 indicates perfect semantic match and higher scores mean more
          relevant results
        
        Returns an empty list if no matches are found.
    
    Example Usage:
        # Basic search
        results = semantic_search("antitrust enforcement against big tech")
        
        # Search only Senate hearings
        results = semantic_search("healthcare reform", filters={"chamber": "Senate"})
        
        # Get more results
        results = semantic_search("foreign election interference", top_k=25)
    """
    return _semantic_search(query, filters, top_k)


@mcp.tool()
def get_hearing(hearing_id: int) -> dict | None:
    """
    Retrieve metadata for a specific congressional hearing by its database ID.
    
    This tool fetches the first chunk of a hearing from the Pinecone vector
    database and returns its associated metadata. Use this to get details
    about a hearing after finding it through semantic_search, or when you
    have a specific hearing ID you want to look up.
    
    The hearing_id corresponds to the internal database identifier assigned
    to each hearing during ingestion. This is different from the GovInfo
    package ID (e.g., "CHRG-118shrg12345").
    
    Args:
        hearing_id: The unique integer database identifier for the hearing.
                    This ID can be found in the metadata of semantic_search
                    results under the "hearing_id" field.
                    
                    Must be a positive integer. Pass the numeric ID directly,
                    not as a string.
    
    Returns:
        A dictionary containing the hearing's metadata if found, with fields:
        - "chunk_id" (int): Database ID of the retrieved chunk
        - "hearing_id" (int): The hearing's database ID (same as input)
        - "speaker_name" (str): Name of the speaker in the first chunk
        - "speaker_role" (str): Role/title of that speaker
        - "hearing_title" (str): Full official title of the hearing
        - "hearing_date" (str): Date the hearing was held
        - "chamber" (str): Congressional chamber - "House" or "Senate"
        
        Returns a dict with "error" key if the hearing ID is not found.
        Returns None if an exception occurs during the lookup.
    
    Example Usage:
        # Get details for hearing with ID 42
        hearing = get_hearing(42)
        if hearing:
            print(f"Title: {hearing['hearing_title']}")
            print(f"Date: {hearing['hearing_date']}")
            print(f"Chamber: {hearing['chamber']}")
        
        # Using with semantic_search results
        results = semantic_search("data privacy legislation")
        for result in results:
            hearing = get_hearing(result["hearing_id"])
            # ... process hearing details
    """
    return _get_hearing(hearing_id)


@mcp.tool()
def get_speaker_testimony(speaker_name: str, topic: str = None) -> list[dict] | None:
    """
    Retrieve all testimony from a specific speaker, optionally filtered by topic.
    
    This tool searches for testimony chunks attributed to a particular speaker
    across all congressional hearings in the database. You can optionally
    provide a topic to find testimony where that speaker discussed a specific
    subject.
    
    Speaker names must match exactly as they appear in the hearing transcripts.
    Use the list_speakers tool first if you're unsure of the exact name format.
    
    Args:
        speaker_name: The exact name of the speaker as it appears in hearing
                      transcripts. This is case-sensitive and must match exactly.
                      
                      Examples:
                      - "Chairman Meuser"
                      - "Secretary Yellen"
                      - "Dr. Anthony Fauci"
                      - "Mr. Smith"
                      
        topic: Optional topic to focus the search. If provided, returns testimony
               where the speaker discussed this specific subject. If omitted,
               returns testimony matching the speaker's name as a general query.
               
               Examples:
               - "inflation and interest rates"
               - "border security measures"
               - "vaccine distribution"
    
    Returns:
        A list of dictionaries containing testimony chunks from the speaker.
        Returns up to 100 results, ordered by semantic relevance.
        
        Each dictionary contains:
        - "hearing_id" (int): Database ID of the hearing
        - "chamber" (str): "House" or "Senate"
        - "hearing_date" (str): Date of the hearing
        - "hearing_title" (str): Full title of the hearing
        - "speaker_name" (str): The speaker's name (matches input)
        - "speaker_role" (str): Speaker's role or title
        - "text" (str): The testimony text
        - "score" (float): Relevance score
        
        Returns None if speaker_name is empty or an error occurs.
    
    Example Usage:
        # Get all testimony from a speaker
        testimony = get_speaker_testimony("Secretary Yellen")
        
        # Get testimony on a specific topic
        testimony = get_speaker_testimony("Chairman Powell", topic="inflation")
    """
    return _get_speaker_testimony(speaker_name, topic)


@mcp.tool()
def get_related_hearings(hearing_id: int) -> list[dict] | None:
    """
    Find hearings that are semantically related to a given hearing.
    
    This tool takes a hearing ID, retrieves its content, and searches for
    other hearings that discuss similar topics or themes. Useful for finding
    related congressional oversight, follow-up hearings, or hearings on the
    same policy area from different committees.
    
    Results are filtered to only include hearings with a similarity score
    above 0.60 to ensure relevance.
    
    Args:
        hearing_id: The database ID of the hearing to find related content for.
                    Obtain this ID from semantic_search results or get_hearing.
    
    Returns:
        A list of dictionaries representing related hearing chunks, excluding
        chunks from the input hearing itself. Only includes results with
        similarity score > 0.60.
        
        Each dictionary contains:
        - "hearing_id" (int): Database ID of the related hearing
        - "chamber" (str): "House" or "Senate"
        - "hearing_date" (str): Date of the hearing
        - "hearing_title" (str): Full title of the hearing
        - "speaker_name" (str): Speaker in this chunk
        - "speaker_role" (str): Speaker's role
        - "text" (str): The testimony text
        - "score" (float): Similarity score (> 0.60)
        
        Returns None if hearing_id is invalid or an error occurs.
    
    Example Usage:
        # Find hearings related to hearing #42
        related = get_related_hearings(42)
        
        # Get unique hearing titles from results
        if related:
            unique_hearings = set(r["hearing_title"] for r in related)
    """
    return _get_related_hearings(hearing_id)


@mcp.tool()
def compare_speakers(speaker_name_1: str, speaker_name_2: str, topic: str) -> dict | None:
    """
    Compare what two different speakers have said about a specific topic.
    
    This tool retrieves testimony from two speakers on the same topic,
    allowing side-by-side comparison of their positions, statements, or
    expertise. Useful for analyzing different perspectives on policy issues,
    comparing witness testimonies, or contrasting partisan viewpoints.
    
    Speaker names must match exactly as they appear in transcripts.
    
    Args:
        speaker_name_1: Exact name of the first speaker to compare.
        
        speaker_name_2: Exact name of the second speaker to compare.
        
        topic: The topic or subject to compare their statements on.
               This should be a natural language description of the subject.
               
               Examples:
               - "cryptocurrency regulation"
               - "vaccine efficacy"
               - "defense spending priorities"
    
    Returns:
        A dictionary containing comparison results with fields:
        - "speaker_name_1" (str): First speaker's name
        - "speaker_name_2" (str): Second speaker's name
        - "topic" (str): The comparison topic
        - "result_1" (list): Up to 10 testimony chunks from speaker 1
        - "result_2" (list): Up to 10 testimony chunks from speaker 2
        
        Each result item contains hearing metadata and testimony text.
        
        Returns None if either speaker name is empty or an error occurs.
    
    Example Usage:
        # Compare two witnesses on the same topic
        comparison = compare_speakers(
            "Dr. Fauci",
            "Dr. Birx",
            "COVID-19 vaccine rollout"
        )
        
        # Access each speaker's testimony
        if comparison:
            fauci_statements = comparison["result_1"]
            birx_statements = comparison["result_2"]
    """
    return _compare_speakers(speaker_name_1, speaker_name_2, topic)


@mcp.tool()
def timeline(topic: str, start_date: str, end_date: str) -> list[dict] | None:
    """
    Get a chronological timeline of testimony on a topic within a date range.
    
    This tool searches for testimony on a given topic and filters results
    to a specific date range, returning them in chronological order. Useful
    for tracking how congressional discussion of an issue evolved over time,
    or for researching testimony during a specific period.
    
    Args:
        topic: The topic to search for in congressional testimony.
               Use natural language descriptions.
               
               Examples:
               - "infrastructure spending"
               - "China trade relations"
               - "social media content moderation"
               
        start_date: The beginning of the date range in ISO format (YYYY-MM-DD).
                    Only hearings on or after this date are included.
                    
                    Example: "2023-01-01"
                    
        end_date: The end of the date range in ISO format (YYYY-MM-DD).
                  Only hearings on or before this date are included.
                  
                  Example: "2023-12-31"
    
    Returns:
        A list of dictionaries representing testimony chunks, sorted
        chronologically by hearing date (earliest first).
        
        Each dictionary contains:
        - "hearing_id" (int): Database ID of the hearing
        - "chamber" (str): "House" or "Senate"
        - "hearing_date" (str): Date of the hearing
        - "hearing_title" (str): Full title of the hearing
        - "speaker_name" (str): Speaker in this chunk
        - "speaker_role" (str): Speaker's role
        - "text" (str): The testimony text
        - "score" (float): Relevance score
        
        Returns None if any required parameter is missing or an error occurs.
    
    Example Usage:
        # Track AI policy discussions in 2023
        timeline_results = timeline(
            "artificial intelligence regulation",
            "2023-01-01",
            "2023-12-31"
        )
        
        # See how discussion evolved
        for entry in timeline_results:
            print(f"{entry['hearing_date']}: {entry['hearing_title']}")
    """
    return _timeline(topic, start_date, end_date)


@mcp.tool()
def list_speakers(hearing_id: int = None) -> list[str] | None:
    """
    Get a list of all unique speaker names in the database or a specific hearing.
    
    This tool queries the database for distinct speaker names. Use it to
    discover who has testified, find the exact spelling of a speaker's name
    before using other tools, or get all participants in a specific hearing.
    
    Args:
        hearing_id: Optional database ID of a specific hearing. If provided,
                    returns only speakers who appeared in that hearing.
                    If omitted or None, returns all unique speakers across
                    the entire database.
    
    Returns:
        A list of strings, each being a unique speaker name.
        Names are returned as they appear in the transcripts.
        
        Examples of returned names:
        - "Chairman Smith"
        - "Secretary Yellen"
        - "Dr. Anthony Fauci"
        - "The Witness"
        - "Mr. Johnson"
        
        Returns None if an error occurs.
    
    Example Usage:
        # Get all speakers in the database
        all_speakers = list_speakers()
        
        # Get speakers from a specific hearing
        hearing_speakers = list_speakers(hearing_id=42)
        
        # Find speakers with a specific name pattern
        all_speakers = list_speakers()
        smiths = [s for s in all_speakers if "Smith" in s]
    """
    return _list_speakers(hearing_id)


@mcp.tool()
def extract_quotes(topic: str, speaker: str = None) -> list[dict] | None:
    """
    Extract notable quotes on a topic, optionally from a specific speaker.
    
    This tool searches for relevant testimony and formats it as quotable
    excerpts with attribution. Uses cross-encoder reranking for higher
    quality results. Ideal for research, journalism, or finding specific
    statements on policy issues.
    
    Args:
        topic: The topic to find quotes about. Use natural language.
               
               Examples:
               - "dangers of artificial intelligence"
               - "benefits of renewable energy"
               - "concerns about election security"
               
        speaker: Optional speaker name to filter quotes. If provided, only
                 returns quotes from that specific person. Must match exactly
                 as it appears in transcripts.
    
    Returns:
        A list of up to 10 dictionaries, each containing a quote with
        full attribution. Results are reranked for quality.
        
        Each dictionary contains:
        - "quote" (str): The testimony text that can be used as a quote
        - "speaker" (str): Name of the person who said it
        - "hearing_title" (str): Title of the hearing
        - "hearing_date" (str): Date of the hearing
        
        Returns None if topic is empty or an error occurs.
    
    Example Usage:
        # Find quotes on a topic from anyone
        quotes = extract_quotes("climate change impact on farmers")
        
        # Find quotes from a specific person
        quotes = extract_quotes("inflation", speaker="Chairman Powell")
        
        # Format a quote for citation
        if quotes:
            q = quotes[0]
            citation = f'"{q["quote"]}" - {q["speaker"]}, {q["hearing_date"]}'
    """
    return _extract_quotes(topic, speaker)


@mcp.tool()
def fact_check(claim: str, context: str = None) -> dict | None:
    """
    Find congressional testimony that may support or refute a claim.
    
    This tool searches for testimony related to a specific claim, returning
    evidence from congressional hearings that can be used to verify or
    contextualize the claim. Uses cross-encoder reranking to find the most
    relevant evidence.
    
    Note: This tool provides relevant testimony as evidence but does not
    make a determination about whether the claim is true or false. That
    analysis should be done by reviewing the returned evidence.
    
    Args:
        claim: The claim or statement to fact-check. Should be a specific,
               verifiable assertion.
               
               Examples:
               - "The border wall reduced illegal crossings by 90%"
               - "Vaccine side effects are underreported"
               - "China manipulates its currency"
               
        context: Optional additional context to improve search accuracy.
                 Can include the source of the claim, time period, or
                 related policy area.
                 
                 Examples:
                 - "Statement made by Senator X in 2023"
                 - "Related to the 2022 infrastructure bill"
    
    Returns:
        A dictionary containing:
        - "claim" (str): The original claim being checked
        - "context" (str): The provided context, if any
        - "evidence" (list): Up to 5 relevant testimony chunks that may
          support, refute, or provide context for the claim
        
        Each evidence item contains full hearing metadata and testimony text.
        
        Returns None if claim is empty or an error occurs.
    
    Example Usage:
        # Basic fact check
        result = fact_check("Social Security will be bankrupt by 2035")
        
        # With additional context
        result = fact_check(
            "The FDA approved the vaccine too quickly",
            context="COVID-19 vaccine approval process"
        )
        
        # Review the evidence
        if result:
            for evidence in result["evidence"]:
                print(f"From {evidence['speaker_name']}:")
                print(evidence["text"])
    """
    return _fact_check(claim, context)


@mcp.tool()
def get_hearing_text(hearing_id: int) -> str | None:
    """
    Get the full text of a hearing by combining all its chunks.
    
    This tool retrieves all testimony chunks from a specific hearing and
    concatenates them into a single text document. Useful when you need
    the complete transcript rather than individual chunks.
    
    Note: Large hearings may have substantial text. Consider using
    get_chunks_by_hearing if you need structured access to individual
    testimony segments.
    
    Args:
        hearing_id: The database ID of the hearing to retrieve.
    
    Returns:
        A string containing the full hearing text, with chunks separated
        by double newlines. The text includes all testimony from all
        speakers in the order they were chunked.
        
        Returns None if:
        - hearing_id is not provided
        - The hearing is not found
        - An error occurs during retrieval
    
    Example Usage:
        # Get full text of a hearing
        full_text = get_hearing_text(42)
        
        if full_text:
            # Count words
            word_count = len(full_text.split())
            
            # Search for specific content
            if "classified" in full_text.lower():
                print("Hearing mentions classified information")
    """
    return _get_hearing_text(hearing_id)


@mcp.tool()
def get_chunks_by_hearing(hearing_id: int) -> list[dict] | None:
    """
    Retrieve all testimony chunks from a specific hearing.
    
    This tool gets every chunk from a hearing while preserving the
    structure and metadata of each chunk. Unlike get_hearing_text which
    returns concatenated text, this returns structured data for each
    testimony segment.
    
    Args:
        hearing_id: The database ID of the hearing to retrieve chunks from.
    
    Returns:
        A list of dictionaries, each representing a testimony chunk from
        the hearing. Chunks are returned in order based on semantic search
        ranking against the hearing title.
        
        Each dictionary contains:
        - "hearing_id" (int): Database ID (same as input)
        - "chamber" (str): "House" or "Senate"
        - "hearing_date" (str): Date of the hearing
        - "hearing_title" (str): Full title of the hearing
        - "speaker_name" (str): Speaker of this chunk
        - "speaker_role" (str): Speaker's role
        - "text" (str): The testimony text
        - "score" (float): Relevance score
        
        Returns None if hearing_id is invalid or an error occurs.
    
    Example Usage:
        # Get all chunks from a hearing
        chunks = get_chunks_by_hearing(42)
        
        if chunks:
            # Count speakers
            speakers = set(c["speaker_name"] for c in chunks)
            print(f"Hearing had {len(speakers)} speakers")
            
            # Find testimony from specific speaker
            chairman_chunks = [c for c in chunks if "Chairman" in c["speaker_name"]]
    """
    return _get_chunks_by_hearing(hearing_id)


@mcp.tool()
def get_legislation_mentioned(hearing_id: int) -> list[dict] | None:
    """
    Extract all legislation references mentioned in a hearing.
    
    This tool scans all testimony chunks from a hearing and extracts
    references to bills, resolutions, and public laws. It recognizes
    standard congressional bill formats and counts how many times each
    piece of legislation is mentioned.
    
    Recognized formats:
    - House bills: H.R. 123
    - Senate bills: S. 456
    - House resolutions: H.Res. 789
    - Senate resolutions: S.Res. 101
    - Joint resolutions: H.J.Res. 50, S.J.Res. 25
    - Concurrent resolutions: H.Con.Res. 10, S.Con.Res. 5
    - Public laws: P.L. 117-58, Public Law 117-58
    
    Args:
        hearing_id: The database ID of the hearing to analyze.
    
    Returns:
        A list of dictionaries, sorted by mention count (most mentioned first).
        
        Each dictionary contains:
        - "bill" (str): The normalized bill/law reference (e.g., "H.R. 1234")
        - "mentions" (int): Number of times it was mentioned in the hearing
        - "context" (str): First 200 characters of a chunk where it appears
        
        Returns an empty list if no legislation is mentioned.
        Returns None if hearing_id is invalid or an error occurs.
    
    Example Usage:
        # Get legislation from a hearing
        legislation = get_legislation_mentioned(42)
        
        if legislation:
            # Show most discussed bills
            for bill in legislation[:5]:
                print(f"{bill['bill']}: mentioned {bill['mentions']} times")
            
            # Find specific bill types
            house_bills = [b for b in legislation if b["bill"].startswith("H.R.")]
    """
    return _get_legislation_mentioned(hearing_id)


@mcp.tool()
def get_all_speakers(limit: int = 100) -> list[dict] | None:
    """
    Get all unique speakers in the database with their activity statistics.
    
    This tool returns a comprehensive list of speakers who have provided
    testimony in congressional hearings, along with statistics about their
    participation. Results are sorted by activity level (most active speakers
    first), making it easy to identify the most frequent witnesses and
    committee members.
    
    This is useful for:
    - Discovering who the most active witnesses are
    - Finding speakers by their role (Chairman, Secretary, Dr., etc.)
    - Getting an overview of all participants in the database
    - Identifying speakers before using other speaker-specific tools
    
    Args:
        limit: Maximum number of speakers to return. Default is 100.
               Use a higher value to get more speakers, or lower for
               just the most active ones.
               
               Recommended values:
               - 10-20: Top most active speakers
               - 50-100: Good overview of active participants
               - 500+: Comprehensive list
    
    Returns:
        A list of dictionaries, sorted by chunk_count (most active first).
        
        Each dictionary contains:
        - "name" (str): The speaker's name as it appears in transcripts
        - "role" (str): The speaker's role (e.g., "Chairman", "Witness", 
          "Secretary of the Treasury", "Unknown" if not specified)
        - "chunk_count" (int): Total number of testimony chunks from this
          speaker - indicates how much they have spoken
        - "hearing_count" (int): Number of unique hearings this speaker
          appeared in - indicates their breadth of participation
        
        Returns None if an error occurs.
    
    Example Usage:
        # Get top 20 most active speakers
        top_speakers = get_all_speakers(limit=20)
        
        # Process results
        if top_speakers:
            for speaker in top_speakers:
                print(f"{speaker['name']} ({speaker['role']})")
                print(f"  - {speaker['chunk_count']} chunks in {speaker['hearing_count']} hearings")
        
        # Find all chairmen
        all_speakers = get_all_speakers(limit=500)
        chairmen = [s for s in all_speakers if "Chairman" in s["name"]]
    """
    return _get_all_speakers(limit)


if __name__ == "__main__":
    mcp.run(transport="stdio")
