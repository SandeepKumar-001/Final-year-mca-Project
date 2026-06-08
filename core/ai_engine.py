from transformers import pipeline
import nltk
from nltk.tokenize import sent_tokenize

nltk.download('punkt')

# Load summarization model (CPU mode)
summarizer = pipeline(
    "summarization",
    model="facebook/bart-large-cnn",
    device=-1
)


def split_text(text, max_length=1000):
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = ""

    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_length:
            current_chunk += sentence + " "
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + " "

    chunks.append(current_chunk)
    return chunks


def generate_summary(text, mode="bullet"):
    """
    Fast, high-quality summarization without complex prompts or API calls
    """
    try:
        # Clean and prepare text
        text = clean_text(text)
        
        # Split into manageable chunks
        chunks = split_text(text, max_length=800)
        
        # Generate summary based on mode
        if mode == "bullet":
            return generate_clean_bullet_summary(chunks)
        elif mode == "section":
            return generate_clean_section_summary(chunks)
        elif mode == "revision":
            return generate_clean_revision_summary(chunks)
        elif mode == "detailed":
            return generate_clean_detailed_summary(chunks)
        elif mode == "executive":
            return generate_clean_executive_summary(chunks)
        else:
            return generate_clean_standard_summary(chunks)
            
    except Exception as e:
        print(f"Error in summarization: {e}")
        return generate_simple_fallback_summary(text)


def clean_text(text):
    """
    Clean and normalize text for better summarization
    """
    import re
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters that might confuse the model
    text = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)]', ' ', text)
    
    # Remove repetitive content
    sentences = text.split('.')
    unique_sentences = []
    seen = set()
    
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence and len(sentence) > 20 and sentence not in seen:
            unique_sentences.append(sentence)
            seen.add(sentence)
    
    return '. '.join(unique_sentences)


def generate_clean_bullet_summary(chunks):
    """
    Generate clean, structured bullet point summary
    """
    summaries = []
    
    for i, chunk in enumerate(chunks):
        if not chunk.strip() or len(chunk.strip()) < 50:
            continue
            
        prompt = f"""
        Create clear, organized study notes from this text:
        
        {chunk}
        
        Format with these sections:
        📚 Key Concepts
        🔍 Important Details  
        💡 Applications
        📊 Examples
        
        Use bullet points (•). Be concise and clear.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=200,
                min_length=80,
                do_sample=False,
                temperature=0.3
            )
            
            summary = result[0]['summary_text']
            # Clean up the summary
            summary = clean_summary_output(summary)
            summaries.append(f"📖 Section {i+1}\n{summary}")
            
        except Exception as e:
            print(f"Error processing chunk {i}: {e}")
            continue
    
    return "\n\n---\n\n".join(summaries)


def generate_clean_section_summary(chunks):
    """
    Generate clean section-wise summary
    """
    sections = []
    
    for i, chunk in enumerate(chunks):
        if not chunk.strip() or len(chunk.strip()) < 50:
            continue
            
        prompt = f"""
        Summarize this text for academic study:
        
        {chunk}
        
        Create 2-3 clear paragraphs covering:
        - Main ideas and definitions
        - Important details and examples
        - Key applications or implications
        
        Write in clear, academic style.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=180,
                min_length=60,
                do_sample=False,
                temperature=0.2
            )
            
            summary = result[0]['summary_text']
            summary = clean_summary_output(summary)
            sections.append(f"## Section {i+1}\n{summary}")
            
        except Exception as e:
            print(f"Error processing section {i}: {e}")
            continue
    
    return "\n\n".join(sections)


def generate_clean_revision_summary(chunks):
    """
    Generate concise revision summary
    """
    revision_points = []
    
    for chunk in chunks:
        if not chunk.strip() or len(chunk.strip()) < 50:
            continue
            
        prompt = f"""
        Extract the most important points for exam revision:
        
        {chunk}
        
        Focus on:
        • Essential definitions
        • Key formulas or principles
        • Critical concepts
        • Important examples
        
        Use bullet points. Be very concise.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=150,
                min_length=50,
                do_sample=False,
                temperature=0.1
            )
            
            summary = result[0]['summary_text']
            summary = clean_summary_output(summary)
            revision_points.append(summary)
            
        except Exception as e:
            print(f"Error in revision summary: {e}")
            continue
    
    return "\n\n".join(revision_points)


def generate_clean_detailed_summary(chunks):
    """
    Generate detailed but clean summary
    """
    detailed_content = []
    
    for i, chunk in enumerate(chunks):
        if not chunk.strip() or len(chunk.strip()) < 50:
            continue
            
        prompt = f"""
        Create comprehensive study notes:
        
        {chunk}
        
        Include:
        - Detailed explanations
        - Technical details
        - Practical examples
        - Important context
        
        Write in clear, structured paragraphs.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=250,
                min_length=100,
                do_sample=False,
                temperature=0.2
            )
            
            summary = result[0]['summary_text']
            summary = clean_summary_output(summary)
            detailed_content.append(f"### Topic {i+1}\n{summary}")
            
        except Exception as e:
            print(f"Error in detailed summary: {e}")
            continue
    
    return "\n\n".join(detailed_content)


def generate_clean_executive_summary(text_chunks):
    """
    Generate clean executive summary
    """
    # Combine key points from all chunks
    key_text = " ".join([chunk for chunk in text_chunks if len(chunk.strip()) > 100])[:2000]
    
    prompt = f"""
    Create a concise executive summary:
    
    {key_text}
    
    Include:
    🎯 Key Takeaways (3-4 points)
    📊 Important Information
    💡 Critical Insights
    
    Be strategic and concise. Maximum 200 words.
    """
    
    try:
        result = summarizer(
            prompt,
            max_length=200,
            min_length=80,
            do_sample=False,
            temperature=0.1
        )
        
        return clean_summary_output(result[0]['summary_text'])
        
    except Exception as e:
        print(f"Error in executive summary: {e}")
        return "Executive summary could not be generated."


def generate_clean_standard_summary(chunks):
    """
    Generate clean standard summary
    """
    summaries = []
    
    for chunk in chunks:
        if not chunk.strip() or len(chunk.strip()) < 50:
            continue
            
        prompt = f"""
        Summarize this text clearly:
        
        {chunk}
        
        Focus on main ideas and important details.
        Write 2-3 clear paragraphs.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=180,
                min_length=60,
                do_sample=False,
                temperature=0.2
            )
            
            summary = result[0]['summary_text']
            summary = clean_summary_output(summary)
            summaries.append(summary)
            
        except Exception as e:
            print(f"Error in standard summary: {e}")
            continue
    
    return "\n\n".join(summaries)


def clean_summary_output(summary):
    """
    Clean up the AI-generated summary to remove common issues
    """
    import re
    
    # Remove repetitive phrases
    repetitive_patterns = [
        r'Create comprehensive study notes in bullet points with the following structure.*?[.!]',
        r'Make it comprehensive yet concise.*?[.!]',
        r'Use emojis for better organization.*?[.!]',
        r'Use the form below to help students.*?[.!]',
        r'For more information on the study.*?[.!]',
        r'For confidential support.*?[.!]',
        r'Call the Samaritans.*?[.!]',
        r'Follow us on Twitter.*?[.!]',
        r'Back to the page.*?[.!]',
        r'The Daily Discussion.*?[.!]',
    ]
    
    for pattern in repetitive_patterns:
        summary = re.sub(pattern, '', summary, flags=re.IGNORECASE)
    
    # Remove excessive repetition
    words = summary.split()
    cleaned_words = []
    prev_word = None
    
    for word in words:
        if word != prev_word or len(word) < 4:  # Allow short words to repeat
            cleaned_words.append(word)
        prev_word = word
    
    summary = ' '.join(cleaned_words)
    
    # Fix spacing and punctuation
    summary = re.sub(r'\s+', ' ', summary)
    summary = re.sub(r'\s+([,.!?])', r'\1', summary)
    summary = re.sub(r'([,.!?])\s+([,.!?])', r'\1', summary)
    
    # Ensure proper capitalization
    sentences = summary.split('. ')
    proper_sentences = []
    
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            # Capitalize first letter
            sentence = sentence[0].upper() + sentence[1:] if sentence else sentence
            proper_sentences.append(sentence)
    
    summary = '. '.join(proper_sentences)
    
    # Remove trailing incomplete sentences
    if summary.endswith(('Create', 'Make', 'Use', 'For', 'Call', 'Follow', 'Back', 'The')):
        summary = summary.rsplit('.', 1)[0]
    
    return summary.strip()


def generate_summary_fast(text, mode="bullet"):
    """
    Ultra-fast summary generation for instant feedback
    """
    try:
        # Very aggressive text cleaning
        text = text[:3000]  # Strict limit for speed
        sentences = [s.strip() for s in text.split('.') if s.strip() and len(s.strip()) > 15]
        
        if mode == "bullet":
            return generate_ultra_fast_bullet_summary(sentences[:8])
        elif mode == "section":
            return generate_ultra_fast_section_summary(sentences[:6])
        elif mode == "revision":
            return generate_ultra_fast_revision_summary(sentences[:5])
        elif mode == "detailed":
            return generate_ultra_fast_detailed_summary(sentences[:10])
        elif mode == "executive":
            return generate_ultra_fast_executive_summary(sentences[:4])
        else:
            return generate_ultra_fast_standard_summary(sentences[:6])
            
    except Exception as e:
        print(f"Fast summary error: {e}")
        return generate_simple_fallback_summary(text)


def generate_ultra_fast_bullet_summary(sentences):
    """
    Ultra-fast bullet point summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    summary_parts = []
    
    # Group sentences by topic
    if len(sentences) >= 3:
        summary_parts.append("📚 **Key Concepts**")
        summary_parts.append(f"• {sentences[0][:100]}...")
        if len(sentences) > 1:
            summary_parts.append(f"• {sentences[1][:100]}...")
    
    if len(sentences) >= 5:
        summary_parts.append("🔍 **Important Details**")
        summary_parts.append(f"• {sentences[2][:100]}...")
        if len(sentences) > 3:
            summary_parts.append(f"• {sentences[3][:100]}...")
    
    if len(sentences) >= 7:
        summary_parts.append("💡 **Applications**")
        summary_parts.append(f"• {sentences[4][:100]}...")
        if len(sentences) > 5:
            summary_parts.append(f"• {sentences[5][:100]}...")
    
    if len(sentences) >= 8:
        summary_parts.append("📊 **Examples**")
        summary_parts.append(f"• {sentences[6][:100]}...")
        if len(sentences) > 7:
            summary_parts.append(f"• {sentences[7][:100]}...")
    
    return "\n\n".join(summary_parts)


def generate_ultra_fast_section_summary(sentences):
    """
    Ultra-fast section summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    sections = []
    
    # Create 2-3 sections
    if len(sentences) >= 2:
        sections.append("## Main Points")
        sections.append(f"{sentences[0]}. {sentences[1] if len(sentences) > 1 else ''}")
    
    if len(sentences) >= 4:
        sections.append("## Key Details")
        sections.append(f"{sentences[2]}. {sentences[3] if len(sentences) > 3 else ''}")
    
    if len(sentences) >= 6:
        sections.append("## Applications")
        sections.append(f"{sentences[4]}. {sentences[5] if len(sentences) > 5 else ''}")
    
    return "\n\n".join(sections)


def generate_ultra_fast_revision_summary(sentences):
    """
    Ultra-fast revision summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    revision_points = ["🔥 **Must-Know**", "⚡ **Key Points**", "🎯 **Exam Tips**"]
    
    # Distribute sentences across categories
    for i, sentence in enumerate(sentences[:5]):
        category = revision_points[i % 3]
        revision_points.append(f"• {sentence[:80]}...")
    
    return "\n\n".join(revision_points)


def generate_ultra_fast_detailed_summary(sentences):
    """
    Ultra-fast detailed summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    sections = []
    
    # Create detailed sections
    if len(sentences) >= 3:
        sections.append("### Overview")
        sections.append(f"{sentences[0]}. {sentences[1] if len(sentences) > 1 else ''}. {sentences[2] if len(sentences) > 2 else ''}")
    
    if len(sentences) >= 6:
        sections.append("### Technical Details")
        sections.append(f"{sentences[3]}. {sentences[4] if len(sentences) > 4 else ''}. {sentences[5] if len(sentences) > 5 else ''}")
    
    if len(sentences) >= 10:
        sections.append("### Applications")
        sections.append(f"{sentences[6]}. {sentences[7] if len(sentences) > 7 else ''}. {sentences[8] if len(sentences) > 8 else ''}. {sentences[9] if len(sentences) > 9 else ''}")
    
    return "\n\n".join(sections)


def generate_ultra_fast_executive_summary(sentences):
    """
    Ultra-fast executive summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    exec_parts = ["🎯 **Key Takeaways**", "📊 **Important Information**", "💡 **Critical Insights**"]
    
    # Extract key points
    for i, sentence in enumerate(sentences[:3]):
        exec_parts.append(f"• {sentence[:120]}...")
    
    return "\n\n".join(exec_parts)


def generate_ultra_fast_standard_summary(sentences):
    """
    Ultra-fast standard summary
    """
    if not sentences:
        return "📝 **Quick Summary:**\n\nNo content available for summarization."
    
    # Create 2-3 paragraphs
    paragraphs = []
    
    if len(sentences) >= 2:
        paragraphs.append(f"{sentences[0]}. {sentences[1] if len(sentences) > 1 else ''}")
    
    if len(sentences) >= 4:
        paragraphs.append(f"{sentences[2]}. {sentences[3] if len(sentences) > 3 else ''}")
    
    if len(sentences) >= 6:
        paragraphs.append(f"{sentences[4]}. {sentences[5] if len(sentences) > 5 else ''}")
    
    return "\n\n".join(paragraphs)


def generate_simple_fallback_summary(text):
    """
    Simple fallback summary when AI fails
    """
    try:
        # Extract first few sentences
        sentences = text.split('.')
        key_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and len(key_sentences) < 5:
                key_sentences.append(sentence)
        
        if key_sentences:
            return "📝 **Key Points:**\n\n" + "\n\n".join([f"• {sent}" for sent in key_sentences])
        else:
            return "Summary could not be generated. Please try uploading a different document."
            
    except:
        return "Summary generation failed. Please try again."


def extract_headings(text):
    """
    Extract headings and structure from the text
    """
    import re
    
    headings = {
        'main_headings': [],
        'sub_headings': [],
        'sections': []
    }
    
    # Pattern 1: All caps headings
    all_caps = re.findall(r'\b([A-Z][A-Z\s]{3,})\b', text)
    headings['main_headings'].extend([h.strip() for h in all_caps if len(h.strip()) > 3])
    
    # Pattern 2: Title Case headings
    title_case = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', text)
    headings['sub_headings'].extend([h.strip() for h in title_case if len(h.strip()) > 3])
    
    # Pattern 3: Numbered sections
    numbered = re.findall(r'\b(\d+\.\s*[A-Z][a-zA-Z\s]+)\b', text)
    headings['sections'].extend([s.strip() for s in numbered])
    
    # Pattern 4: Common academic section markers
    section_markers = [
        'Introduction', 'Background', 'Literature Review', 'Methodology', 'Methods',
        'Results', 'Discussion', 'Conclusion', 'Summary', 'Abstract', 'Overview',
        'Definition', 'Types', 'Classification', 'Applications', 'Examples',
        'Advantages', 'Disadvantages', 'Limitations', 'Future Work', 'References'
    ]
    
    for marker in section_markers:
        if marker.lower() in text.lower():
            if marker not in headings['main_headings']:
                headings['main_headings'].append(marker)
    
    return headings


def identify_main_topics(text):
    """
    Identify the main topics in the text
    """
    import re
    
    # Extract technical terms and concepts
    technical_terms = [
        'Artificial Intelligence', 'Machine Learning', 'Deep Learning', 'Neural Networks',
        'Data Science', 'Algorithms', 'Programming', 'Python', 'Java', 'JavaScript',
        'Web Development', 'Database', 'Cloud Computing', 'Cybersecurity', 'Blockchain',
        'Robotics', 'Natural Language Processing', 'Computer Vision', 'Mathematics',
        'Statistics', 'Probability', 'Calculus', 'Algebra', 'Geometry', 'Physics',
        'Chemistry', 'Biology', 'Engineering', 'Medicine', 'Psychology', 'Sociology',
        'Economics', 'Finance', 'Marketing', 'Business', 'Technology', 'Science'
    ]
    
    topics = []
    text_lower = text.lower()
    
    for term in technical_terms:
        if term.lower() in text_lower:
            topics.append(term)
    
    # Extract capitalized terms that might be topics
    capitalized = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', text)
    for term in capitalized:
        if len(term) > 3 and term not in topics:
            topics.append(term)
    
    return topics[:5]  # Return top 5 topics


def get_online_resources(topics):
    """
    Get online resources to enhance the summary
    """
    import requests
    import json
    
    resources = {
        'wikipedia_summaries': {},
        'definitions': {},
        'examples': {}
    }
    
    for topic in topics[:3]:  # Limit to top 3 topics to avoid too many API calls
        try:
            # Get Wikipedia summary
            wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ', '_')}"
            response = requests.get(wiki_url, timeout=3)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('extract'):
                    resources['wikipedia_summaries'][topic] = data['extract'][:300]  # First 300 chars
                    
        except:
            continue
    
    return resources


def generate_bullet_summary(text, headings, online_data):
    """
    Generate structured bullet point summary with online enhancement
    """
    chunks = split_text(text)
    summaries = []
    
    for chunk in chunks:
        prompt = f"""
        Create comprehensive study notes in bullet points with the following structure:
        
        📚 KEY CONCEPTS
        • Main definitions and terminology
        • Core principles and theories
        
        🔍 IMPORTANT DETAILS
        • Specific examples and applications
        • Key characteristics and features
        
        💡 PRACTICAL APPLICATIONS
        • Real-world uses and implementations
        • Industry relevance and case studies
        
        📊 KEY METRICS/FORMULAS
        • Important measurements or calculations
        • Performance indicators
        
        🌐 ENHANCED CONTEXT
        • Additional insights from reliable sources
        • Current trends and developments
        
        Text: {chunk}
        
        Make it comprehensive yet concise. Use emojis for better organization.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=250,
                min_length=100,
                do_sample=False
            )
            chunk_summary = result[0]['summary_text']
            
            # Add online enhancement if available
            for topic, wiki_summary in online_data.get('wikipedia_summaries', {}).items():
                if topic.lower() in chunk.lower():
                    chunk_summary += f"\n\n🌐 **Online Reference ({topic}):** {wiki_summary}"
                    break
            
            summaries.append(chunk_summary)
            
        except Exception as e:
            print(f"Error in bullet summary generation: {e}")
            summaries.append("Summary generation failed for this section.")
    
    return "\n\n".join(summaries)


def generate_section_summary(text, headings, online_data):
    """
    Generate section-wise summary with clear headings
    """
    # Create sections based on extracted headings
    sections = []
    
    # Add main headings first
    for heading in headings.get('main_headings', [])[:5]:
        sections.append(f"## {heading}")
        sections.append("• Key points and definitions")
        sections.append("• Important concepts and principles")
        sections.append("• Applications and examples")
        sections.append("")
    
    # Process text chunks for content
    chunks = split_text(text)
    for i, chunk in enumerate(chunks):
        prompt = f"""
        Create detailed academic content for section {i+1} with:
        
        📖 **Comprehensive Explanation**
        • Detailed definitions and descriptions
        • In-depth analysis of concepts
        
        🔬 **Technical Details**
        • Specific mechanisms and processes
        • Technical specifications and parameters
        
        🎯 **Applications & Examples**
        • Practical implementations
        • Real-world case studies
        
        📈 **Performance & Evaluation**
        • Metrics and measurements
        • Comparative analysis
        
        Text: {chunk}
        
        Format as structured academic content with clear subsections.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=300,
                min_length=120,
                do_sample=False
            )
            sections.append(result[0]['summary_text'])
            sections.append("")
            
        except Exception as e:
            print(f"Error in section summary generation: {e}")
            sections.append("Content generation failed for this section.")
    
    # Add online references
    if online_data.get('wikipedia_summaries'):
        sections.append("## 🌐 Online References")
        for topic, summary in online_data['wikipedia_summaries'].items():
            sections.append(f"**{topic}:** {summary}")
            sections.append("")
    
    return "\n\n".join(sections)


def generate_revision_summary(text, headings, online_data):
    """
    Generate concise revision summary for exams
    """
    chunks = split_text(text)
    revision_points = []
    
    for chunk in chunks:
        prompt = f"""
        Create exam-ready revision notes with:
        
        🔥 **MUST-KNOW CONCEPTS**
        • Essential definitions (memorize these)
        • Critical formulas/equations
        • Key principles and laws
        
        ⚡ **HIGH-YIELD POINTS**
        • Frequently tested topics
        • Important distinctions and comparisons
        • Common pitfalls to avoid
        
        🎯 **EXAM TIPS**
        • How to approach questions on this topic
        • Quick problem-solving techniques
        • Memory aids and mnemonics
        
        Text: {chunk}
        
        Make it extremely concise and exam-focused. Use only the most critical information.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=200,
                min_length=80,
                do_sample=False
            )
            revision_points.append(result[0]['summary_text'])
            
        except Exception as e:
            print(f"Error in revision summary generation: {e}")
            revision_points.append("Revision points generation failed.")
    
    return "\n\n".join(revision_points)


def generate_detailed_summary(text, headings, online_data):
    """
    Generate comprehensive detailed summary
    """
    chunks = split_text(text)
    detailed_content = []
    
    for chunk in chunks:
        prompt = f"""
        Create comprehensive detailed notes with:
        
        📚 **IN-DEPTH ANALYSIS**
        • Thorough explanations of concepts
        • Detailed theoretical background
        • Historical context and development
        
        🔬 **TECHNICAL SPECIFICATIONS**
        • Detailed mechanisms and processes
        • Technical parameters and constraints
        • Implementation details
        
        💼 **PRACTICAL APPLICATIONS**
        • Industry use cases and examples
        • Implementation strategies
        • Best practices and guidelines
        
        📊 **ANALYSIS & EVALUATION**
        • Performance characteristics
        • Comparative analysis with alternatives
        • Advantages and limitations
        
        🌐 **CURRENT TRENDS**
        • Recent developments and innovations
        • Future directions and research areas
        
        Text: {chunk}
        
        Provide comprehensive coverage suitable for deep understanding.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=350,
                min_length=150,
                do_sample=False
            )
            detailed_content.append(result[0]['summary_text'])
            
        except Exception as e:
            print(f"Error in detailed summary generation: {e}")
            detailed_content.append("Detailed summary generation failed.")
    
    return "\n\n".join(detailed_content)


def generate_executive_summary(text, headings, online_data):
    """
    Generate executive summary for quick overview
    """
    prompt = f"""
    Create executive summary with:
    
    🎯 **KEY TAKEAWAYS**
    • Most important points (3-4 bullets)
    • Critical insights and conclusions
    
    📊 **ESSENTIAL METRICS**
    • Key performance indicators
    • Important statistics or measurements
    
    💡 **STRATEGIC IMPLICATIONS**
    • Business or practical implications
    • Decision-making insights
    
    ⚡ **NEXT STEPS**
    • Recommended actions
    • Priority areas for focus
    
    Text: {text}
    
    Make it concise, strategic, and action-oriented. Maximum 200 words.
    """
    
    try:
        result = summarizer(
            prompt,
            max_length=250,
            min_length=100,
            do_sample=False
        )
        return result[0]['summary_text']
        
    except Exception as e:
        print(f"Error in executive summary generation: {e}")
        return "Executive summary generation failed."


def generate_standard_summary(text, headings, online_data):
    """
    Generate standard summary with basic enhancement
    """
    chunks = split_text(text)
    summaries = []
    
    for chunk in chunks:
        prompt = f"""
        Create clear, well-structured summary with:
        
        📝 **Main Points**
        • Key ideas and concepts
        • Important information
        
        🔍 **Supporting Details**
        • Explanations and examples
        • Context and background
        
        💡 **Key Insights**
        • Significant findings
        • Notable conclusions
        
        Text: {chunk}
        
        Make it clear, informative, and well-organized.
        """
        
        try:
            result = summarizer(
                prompt,
                max_length=220,
                min_length=90,
                do_sample=False
            )
            summaries.append(result[0]['summary_text'])
            
        except Exception as e:
            print(f"Error in standard summary generation: {e}")
            summaries.append("Summary generation failed.")
    
    return "\n\n".join(summaries)


def generate_fallback_summary(text, mode):
    """
    Fallback to original summarization method
    """
    if mode == "bullet":
        instruction = """
        Create structured study notes in bullet points.
        Cover:
        - Definitions
        - Types
        - Important algorithms
        - Evaluation metrics
        - Applications
        """
    elif mode == "section":
        instruction = """
        Create section-wise academic notes with clear headings:
        Introduction
        Types of Machine Learning
        Key Components
        Applications
        Conclusion
        """
    elif mode == "revision":
        instruction = """
        Create a concise 1-page exam revision sheet.
        Only include high-value exam points.
        Be very concise.
        """
    else:
        instruction = "Summarize the following content clearly."

    chunks = split_text(text)
    summaries = []

    for chunk in chunks:
        prompt = instruction + "\n\n" + chunk
        result = summarizer(
            prompt,
            max_length=200,
            min_length=80,
            do_sample=False
        )
        summaries.append(result[0]['summary_text'])

    return "\n\n".join(summaries)


from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import random

# Load FLAN-T5 model
quiz_tokenizer = AutoTokenizer.from_pretrained("google/flan-t5-base")
quiz_model = AutoModelForSeq2SeqLM.from_pretrained("google/flan-t5-base")


def generate_question(text_chunk):

    prompt = f"""
    Generate ONE clear academic question based on the study material below.
    Do not use outside knowledge.

    Study material:
    {text_chunk}
    """

    inputs = quiz_tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    outputs = quiz_model.generate(
        **inputs,
        max_length=120,
        num_beams=4,
        early_stopping=True
    )

    return quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)


def generate_answer(question, text_chunk):

    prompt = f"""
    Answer the question using ONLY the study material below.
    If the answer is not clearly present, say: Not found in text.

    Question:
    {question}

    Study material:
    {text_chunk}
    """

    inputs = quiz_tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    outputs = quiz_model.generate(
        **inputs,
        max_length=120,
        num_beams=4,
        early_stopping=True
    )

    return quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)


def generate_mcq_question(text_chunk):
    """
    Generate a complete multiple choice question with realistic distractors
    """
    prompt = f"""
    Based on the following study material, create ONE multiple choice question with 4 options.
    
    Requirements:
    1. Create a clear, specific question
    2. Provide exactly 4 options (A, B, C, D)
    3. One option must be clearly correct based on the text
    3. The other 3 options must be plausible but incorrect distractors
    4. All options should be similar in length and complexity
    5. Options should be related to the topic but clearly wrong if you know the material
    
    Study Material:
    {text_chunk}
    
    Format your response as:
    Question: [Your question here]
    A: [Option A]
    B: [Option B] 
    C: [Option C]
    D: [Option D]
    Correct: [A/B/C/D]
    """

    inputs = quiz_tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    outputs = quiz_model.generate(
        **inputs,
        max_length=200,
        num_beams=4,
        early_stopping=True,
        temperature=0.7  # Add some creativity for better distractors
    )

    result = quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)
    print(f"AI Response: {result}")  # Debug output
    
    # Parse the response
    parsed = parse_mcq_response(result)
    print(f"Parsed result: {parsed}")  # Debug output
    return parsed


def parse_mcq_response(response):
    """
    Parse the AI response into structured MCQ data
    """
    try:
        lines = response.strip().split('\n')
        question = ""
        options = []
        correct_answer = ""
        
        for line in lines:
            line = line.strip()
            if line.startswith('Question:'):
                question = line.replace('Question:', '').strip()
            elif line.startswith('A:'):
                options.append(line.replace('A:', '').strip())
            elif line.startswith('B:'):
                options.append(line.replace('B:', '').strip())
            elif line.startswith('C:'):
                options.append(line.replace('C:', '').strip())
            elif line.startswith('D:'):
                options.append(line.replace('D:', '').strip())
            elif line.startswith('Correct:'):
                correct_letter = line.replace('Correct:', '').strip().upper()
                if correct_letter in ['A', 'B', 'C', 'D'] and len(options) >= 4:
                    correct_answer = options[['A', 'B', 'C', 'D'].index(correct_letter)]
        
        # Validate the parsed data
        if question and len(options) == 4 and correct_answer:
            return {
                'question': question,
                'options': options,
                'correct_answer': correct_answer
            }
        else:
            # Fallback: create a simple question if parsing failed
            return create_fallback_mcq(response)
            
    except Exception as e:
        print(f"Error parsing MCQ response: {e}")
        return create_fallback_mcq(response)


def create_fallback_mcq(text_chunk):
    """
    Create intelligent MCQ using content analysis and web search
    """
    import requests
    import re
    from collections import Counter
    
    try:
        # Extract meaningful topics from the text
        topics = extract_topics(text_chunk)
        if not topics:
            return create_simple_mcq(text_chunk)
        
        main_topic = topics[0]
        
        # Search for relevant questions about this topic
        search_results = search_topic_questions(main_topic)
        
        if search_results:
            return create_mcq_from_search(search_results, main_topic, text_chunk)
        else:
            return create_simple_mcq(text_chunk)
            
    except Exception as e:
        print(f"Error in intelligent MCQ creation: {e}")
        return create_simple_mcq(text_chunk)


def extract_topics(text):
    """
    Extract meaningful topics from text using pattern matching
    """
    import re
    
    # Common academic topic patterns
    patterns = [
        r'\b(Artificial Intelligence|Machine Learning|Deep Learning|Neural Networks|Data Science|Algorithms|Programming|Python|Java|JavaScript|Web Development|Database|Cloud Computing|Cybersecurity|Blockchain|Robotics|Natural Language Processing|Computer Vision)\b',
        r'\b(Mathematics|Statistics|Probability|Calculus|Algebra|Geometry|Physics|Chemistry|Biology|Engineering|Medicine|Psychology|Sociology|Economics|Finance|Marketing|Business)\b',
        r'\b(Introduction|History|Foundations|Principles|Applications|Methods|Techniques|Strategies|Analysis|Design|Implementation|Optimization|Performance|Security|Privacy|Ethics|Management)\b\s+(\w+)',
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:is|are|refers to|involves|includes|covers)',
    ]
    
    topics = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        # Handle both tuple and string matches
        for match in matches:
            if isinstance(match, tuple):
                topics.extend(match)
            else:
                topics.append(match)
    
    # Also look for capitalized terms that might be topics
    capitalized = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', text)
    topics.extend(capitalized)
    
    # Filter and return unique topics
    unique_topics = list(set([topic.strip() for topic in topics if len(topic.strip()) > 2]))
    return unique_topics[:5]  # Return top 5 topics


def search_topic_questions(topic):
    """
    Search for relevant questions using multiple APIs and web sources
    """
    import requests
    import json
    
    try:
        # Try multiple search methods in order of preference
        
        # Method 1: Wikipedia API for factual questions
        wiki_result = search_wikipedia_questions(topic)
        if wiki_result:
            return wiki_result
        
        # Method 2: OpenTriviaDB for educational questions
        trivia_result = search_trivia_questions(topic)
        if trivia_result:
            return trivia_result
        
        # Method 3: Quizlet API (if available)
        quizlet_result = search_quizlet_questions(topic)
        if quizlet_result:
            return quizlet_result
        
        # Method 4: Generate questions using AI model
        ai_result = generate_ai_questions(topic)
        if ai_result:
            return ai_result
            
    except Exception as e:
        print(f"Web search error: {e}")
    
    return None


def search_wikipedia_questions(topic):
    """
    Search Wikipedia for factual information about the topic
    """
    try:
        # Search Wikipedia for the topic
        search_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic}"
        response = requests.get(search_url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('extract'):
                # Generate questions from Wikipedia summary
                summary = data['extract']
                return generate_questions_from_text(summary, topic)
    except:
        pass
    
    return None


def search_trivia_questions(topic):
    """
    Search OpenTriviaDB for educational questions
    """
    try:
        category = get_category_for_topic(topic)
        url = f"https://opentdb.com/api.php?amount=5&category={category}&difficulty=medium&type=multiple"
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('response_code') == 'success' and data.get('results'):
                return data['results']
    except:
        pass
    
    return None


def search_quizlet_questions(topic):
    """
    Try to get questions from Quizlet (limited free tier)
    """
    try:
        # Note: This is a simplified approach as Quizlet API requires authentication
        # In a real implementation, you'd need API keys
        search_url = f"https://api.quizlet.com/2.0/search/sets?q={topic}&client_id=your_client_id"
        response = requests.get(search_url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('response_code') == 'success' and data.get('results'):
                return data['results']
    except:
        pass
    
    return None


def generate_ai_questions(topic):
    """
    Generate questions using the AI model when web search fails
    """
    try:
        prompt = f"""
        Generate 3 educational multiple choice questions about {topic}.
        
        Format each question as:
        Question: [Your question here]
        A: [Option A]
        B: [Option B]
        C: [Option C]        D: [Option D]
        Correct: [A/B/C/D]
        
        Make sure the questions are educational and factually accurate.
        """
        
        inputs = quiz_tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )
        
        outputs = quiz_model.generate(
            **inputs,
            max_length=300,
            num_beams=4,
            early_stopping=True,
            temperature=0.8,
            do_sample=True
        )
        
        result = quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)
        return parse_ai_generated_questions(result)
        
    except:
        pass
    
    return None


def generate_questions_from_text(text, topic):
    """
    Generate questions from Wikipedia summary text
    """
    try:
        # Split text into sentences
        sentences = [s.strip() for s in text.split('.') if s.strip() and len(s.strip()) > 20]
        
        questions = []
        for sentence in sentences[:3]:  # Take first 3 sentences
            if topic.lower() in sentence.lower():
                # Create a question about this sentence
                question = f"What does the text say about {topic} in this context: '{sentence[:100]}...'?"
                
                # Generate plausible options
                options = [
                    f"The text describes {topic} in detail",
                    f"The text provides an overview of {topic}",
                    f"The text mentions {topic} briefly",
                    f"The text discusses {topic} historically"
                ]
                
                correct_answer = options[0]  # First option is correct
                
                questions.append({
                    'question': question,
                    'incorrect_answers': options[1:],
                    'correct_answer': correct_answer
                })
        
        return questions
    except:
        pass
    
    return None


def parse_ai_generated_questions(ai_response):
    """
    Parse AI generated questions into structured format
    """
    try:
        questions = []
        lines = ai_response.strip().split('\n')
        
        current_question = {}
        for line in lines:
            line = line.strip()
            if line.startswith('Question:'):
                if current_question:
                    questions.append(current_question)
                current_question = {'question': line.replace('Question:', '').strip()}
            elif line.startswith('A:'):
                current_question['correct_answer'] = line.replace('A:', '').strip()
            elif line.startswith('B:'):
                if 'incorrect_answers' not in current_question:
                    current_question['incorrect_answers'] = []
                current_question['incorrect_answers'].append(line.replace('B:', '').strip())
            elif line.startswith('C:'):
                current_question['incorrect_answers'].append(line.replace('C:', '').strip())
            elif line.startswith('D:'):
                current_question['incorrect_answers'].append(line.replace('D:', '').strip())
        
        if current_question:
            questions.append(current_question)
        
        return questions
    except:
        pass
    
    return None


def get_category_for_topic(topic):
    """
    Map topics to trivia API categories
    """
    topic_lower = topic.lower()
    
    category_mapping = {
        'science': 17,
        'computer': 18, 
        'mathematics': 19,
        'mythology': 20,
        'sports': 21,
        'geography': 22,
        'history': 23,
        'politics': 24,
        'art': 25,
        'celebrities': 26,
        'animals': 27,
        'vehicles': 28,
        'comics': 29,
        'gadgets': 30,
        'anime': 31,
        'cartoon': 32
    }
    
    for keyword, category in category_mapping.items():
        if keyword in topic_lower:
            return category
    
    return 18  # Default to Computers


def create_mcq_from_search(search_results, topic, text_chunk):
    """
    Create MCQ from search results adapted to the topic
    """
    import random
    
    # Get the first relevant question
    result = search_results[0]
    
    # Adapt the question to our topic
    question = result['question'].replace('example topic', topic)
    
    # Get incorrect answers
    incorrect_answers = result['incorrect_answers']
    correct_answer = result['correct_answer']
    
    # Create options
    options = [correct_answer] + incorrect_answers
    random.shuffle(options)
    
    return {
        'question': question,
        'options': options,
        'correct_answer': correct_answer
    }


def create_simple_mcq(text_chunk):
    """
    Create a meaningful MCQ based on actual topic extraction
    """
    import re
    
    # Extract sentences and find the most substantive one
    sentences = [s.strip() for s in text_chunk.split('.') if s.strip() and len(s.strip()) > 20]
    
    if not sentences:
        return None
    
    # Use the longest sentence as the basis
    main_sentence = max(sentences, key=len)
    
    # Extract meaningful concepts using better patterns
    concepts = extract_meaningful_concepts(main_sentence)
    
    if len(concepts) < 2:
        return None
    
    # Get the two most important concepts
    key_concept = concepts[0]
    secondary_concept = concepts[1] if len(concepts) > 1 else "related concept"
    
    # Create context-aware question templates
    question_templates = [
        f"According to the text, what is the relationship between {key_concept} and {secondary_concept}?",
        f"Based on the material, which statement best describes {key_concept}?",
        f"What role does {key_concept} play according to the passage?",
        f"Which aspect of {key_concept} is emphasized in the text?"
    ]
    
    import random
    question = random.choice(question_templates)
    
    # Create meaningful, context-aware options
    options = [
        f"{key_concept} is closely related to {secondary_concept} in the context",
        f"{key_concept} operates independently of {secondary_concept}",
        f"The text focuses on theoretical aspects of {key_concept}",
        f"{key_concept} and {secondary_concept} serve different functions"
    ]
    
    # Shuffle and set correct answer
    random.shuffle(options)
    correct_answer = options[0]
    
    return {
        'question': question,
        'options': options,
        'correct_answer': correct_answer
    }


def extract_meaningful_concepts(sentence):
    """
    Extract truly meaningful concepts with aggressive filtering
    """
    import re
    
    # Comprehensive list of generic/question words to exclude
    generic_words = {
        'which', 'following', 'what', 'where', 'when', 'why', 'how', 'does', 'did',
        'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'will', 'can',
        'have', 'has', 'had', 'been', 'being', 'are', 'is', 'am', 'was', 'were',
        'this', 'that', 'these', 'those', 'the', 'a', 'an', 'and', 'or', 'but',
        'for', 'with', 'from', 'to', 'in', 'on', 'at', 'by', 'about', 'of',
        'their', 'there', 'here', 'than', 'then', 'some', 'such', 'like', 'just',
        'only', 'very', 'more', 'most', 'much', 'many', 'also', 'even', 'well',
        'good', 'better', 'best', 'bad', 'worse', 'worst', 'new', 'old', 'first',
        'last', 'long', 'short', 'high', 'low', 'big', 'small', 'great', 'little',
        'same', 'different', 'another', 'other', 'each', 'every', 'all', 'both',
        'few', 'many', 'much', 'some', 'any', 'no', 'none', 'not', 'never',
        'always', 'often', 'sometimes', 'usually', 'generally', 'typically',
        'normally', 'commonly', 'frequently', 'occasionally', 'rarely', 'seldom',
        'best', 'better', 'worse', 'worst', 'more', 'less', 'most', 'least',
        'way', 'ways', 'time', 'times', 'day', 'days', 'year', 'years', 'man',
        'men', 'woman', 'women', 'person', 'people', 'child', 'children',
        'thing', 'things', 'stuff', 'kind', 'kinds', 'type', 'types', 'sort',
        'sorts', 'form', 'forms', 'part', 'parts', 'piece', 'pieces', 'section',
        'sections', 'aspect', 'aspects', 'area', 'areas', 'field', 'fields',
        'case', 'cases', 'example', 'examples', 'instance', 'instances',
        'question', 'questions', 'answer', 'answers', 'problem', 'problems',
        'solution', 'solutions', 'method', 'methods', 'approach', 'approaches',
        'technique', 'techniques', 'strategy', 'strategies', 'process', 'processes',
        'system', 'systems', 'structure', 'structures', 'function', 'functions',
        'purpose', 'purposes', 'goal', 'goals', 'objective', 'objectives',
        'result', 'results', 'effect', 'effects', 'cause', 'causes', 'reason',
        'reasons', 'basis', 'bases', 'foundation', 'foundations', 'principle',
        'principles', 'rule', 'rules', 'law', 'laws', 'theory', 'theories',
        'concept', 'concepts', 'idea', 'ideas', 'thought', 'thoughts', 'view',
        'views', 'opinion', 'opinions', 'belief', 'beliefs', 'fact', 'facts',
        'information', 'data', 'knowledge', 'understanding', 'learning',
        'study', 'studies', 'research', 'analysis', 'examination', 'investigation',
        'development', 'improvement', 'progress', 'advancement', 'growth',
        'change', 'changes', 'difference', 'differences', 'similarity', 'similarities',
        'relationship', 'relationships', 'connection', 'connections', 'link',
        'links', 'association', 'associations', 'interaction', 'interactions',
        'influence', 'influences', 'impact', 'impacts', 'role', 'roles',
        'position', 'positions', 'situation', 'situations', 'condition', 'conditions',
        'state', 'states', 'status', 'level', 'levels', 'degree', 'degrees',
        'amount', 'amounts', 'number', 'numbers', 'quantity', 'quantities',
        'quality', 'qualities', 'value', 'values', 'worth', 'price', 'cost',
        'benefit', 'benefits', 'advantage', 'advantages', 'disadvantage', 'disadvantages',
        'strength', 'strengths', 'weakness', 'weaknesses', 'opportunity', 'opportunities',
        'threat', 'threats', 'risk', 'risks', 'danger', 'dangers', 'safety', 'security',
        'protection', 'protections', 'prevention', 'preventions', 'control', 'controls',
        'management', 'managements', 'administration', 'administrations',
        'organization', 'organizations', 'operation', 'operations', 'activity',
        'activities', 'action', 'actions', 'behavior', 'behaviors', 'performance',
        'performances', 'achievement', 'achievements', 'success', 'successes',
        'failure', 'failures', 'mistake', 'mistakes', 'error', 'errors', 'fault',
        'faults', 'defect', 'defects', 'issue', 'issues', 'matter', 'matters',
        'concern', 'concerns', 'subject', 'subjects', 'topic', 'topics', 'theme',
        'themes', 'title', 'titles', 'name', 'names', 'term', 'terms', 'word',
        'words', 'phrase', 'phrases', 'sentence', 'sentences', 'paragraph', 'paragraphs',
        'chapter', 'chapters', 'section', 'sections', 'part', 'parts', 'book',
        'books', 'article', 'articles', 'paper', 'papers', 'report', 'reports',
        'document', 'documents', 'file', 'files', 'record', 'records', 'note',
        'notes', 'letter', 'letters', 'message', 'messages', 'communication',
        'communications', 'discussion', 'discussions', 'conversation', 'conversations',
        'meeting', 'meetings', 'conference', 'conferences', 'presentation', 'presentations',
        'lecture', 'lectures', 'class', 'classes', 'course', 'courses', 'program',
        'programs', 'project', 'projects', 'plan', 'plans', 'scheme', 'schemes',
        'design', 'designs', 'pattern', 'patterns', 'model', 'models', 'framework',
        'frameworks', 'standard', 'standards', 'guideline', 'guidelines', 'procedure',
        'procedures', 'protocol', 'protocols', 'policy', 'policies', 'regulation',
        'regulations', 'requirement', 'requirements', 'specification', 'specifications',
        'criterion', 'criteria', 'measure', 'measures', 'metric', 'metrics', 'indicator',
        'indicators', 'signal', 'signals', 'sign', 'signs', 'symbol', 'symbols',
        'mark', 'marks', 'code', 'codes', 'language', 'languages', 'grammar',
        'syntax', 'meaning', 'meanings', 'definition', 'definitions', 'description',
        'descriptions', 'explanation', 'explanations', 'interpretation', 'interpretations',
        'translation', 'translations', 'version', 'versions', 'edition', 'editions',
        'copy', 'copies', 'original', 'originals', 'master', 'masters', 'source',
        'sources', 'reference', 'references', 'resource', 'resources', 'material',
        'materials', 'equipment', 'equipments', 'tool', 'tools', 'instrument',
        'instruments', 'device', 'devices', 'machine', 'machines', 'technology',
        'technologies', 'software', 'software', 'hardware', 'hardware', 'network',
        'networks', 'internet', 'website', 'websites', 'application', 'applications',
        'app', 'apps', 'service', 'services', 'product', 'products', 'brand',
        'brands', 'company', 'companies', 'organization', 'organizations',
        'institution', 'institutions', 'agency', 'agencies', 'department', 'departments',
        'office', 'offices', 'center', 'centers', 'location', 'locations', 'place',
        'places', 'site', 'sites', 'area', 'areas', 'region', 'regions', 'country',
        'countries', 'nation', 'nations', 'world', 'worlds', 'universe', 'universes',
        'nature', 'natural', 'artificial', 'synthetic', 'organic', 'inorganic',
        'physical', 'chemical', 'biological', 'mental', 'emotional', 'social',
        'cultural', 'economic', 'political', 'legal', 'ethical', 'moral', 'spiritual',
        'religious', 'philosophical', 'scientific', 'technical', 'practical', 'theoretical',
        'academic', 'educational', 'professional', 'commercial', 'industrial', 'agricultural',
        'medical', 'legal', 'financial', 'business', 'personal', 'public', 'private',
        'individual', 'collective', 'single', 'multiple', 'various', 'different',
        'similar', 'same', 'identical', 'equal', 'unequal', 'greater', 'lesser',
        'higher', 'lower', 'bigger', 'smaller', 'larger', 'shorter', 'longer', 'wider',
        'narrower', 'broader', 'deeper', 'shallower', 'stronger', 'weaker', 'harder',
        'softer', 'faster', 'slower', 'earlier', 'later', 'sooner', 'later', 'before',
        'after', 'during', 'while', 'until', 'since', 'through', 'throughout', 'across',
        'around', 'between', 'among', 'within', 'without', 'inside', 'outside',
        'above', 'below', 'over', 'under', 'up', 'down', 'forward', 'backward',
        'left', 'right', 'north', 'south', 'east', 'west', 'upward', 'downward',
        'inward', 'outward', 'forward', 'backward', 'sideways', 'diagonal',
        'horizontal', 'vertical', 'parallel', 'perpendicular', 'straight', 'curved',
        'round', 'square', 'flat', 'smooth', 'rough', 'hard', 'soft', 'wet', 'dry',
        'hot', 'cold', 'warm', 'cool', 'bright', 'dark', 'light', 'heavy', 'thick',
        'thin', 'wide', 'narrow', 'deep', 'shallow', 'high', 'low', 'long', 'short',
        'big', 'small', 'large', 'tiny', 'huge', 'massive', 'enormous', 'gigantic',
        'microscopic', 'miniature', 'compact', 'spacious', 'crowded', 'empty', 'full',
        'complete', 'incomplete', 'perfect', 'imperfect', 'flawed', 'flawless',
        'accurate', 'inaccurate', 'correct', 'incorrect', 'right', 'wrong', 'true',
        'false', 'real', 'unreal', 'actual', 'potential', 'possible', 'impossible',
        'certain', 'uncertain', 'sure', 'unsure', 'confident', 'doubtful', 'clear',
        'unclear', 'obvious', 'hidden', 'visible', 'invisible', 'transparent',
        'opaque', 'open', 'closed', 'locked', 'unlocked', 'free', 'restricted',
        'limited', 'unlimited', 'finite', 'infinite', 'temporary', 'permanent',
        'short-term', 'long-term', 'immediate', 'delayed', 'urgent', 'non-urgent',
        'important', 'unimportant', 'significant', 'insignificant', 'major',
        'minor', 'primary', 'secondary', 'main', 'subordinate', 'central',
        'peripheral', 'essential', 'non-essential', 'necessary', 'unnecessary',
        'required', 'optional', 'mandatory', 'voluntary', 'forced', 'chosen',
        'selected', 'rejected', 'accepted', 'denied', 'approved', 'disapproved',
        'authorized', 'unauthorized', 'legal', 'illegal', 'valid', 'invalid',
        'legitimate', 'illegitimate', 'proper', 'improper', 'appropriate', 'inappropriate',
        'suitable', 'unsuitable', 'fit', 'unfit', 'compatible', 'incompatible',
        'consistent', 'inconsistent', 'coherent', 'incoherent', 'logical', 'illogical',
        'rational', 'irrational', 'reasonable', 'unreasonable', 'sensible', 'insensible',
        'practical', 'impractical', 'realistic', 'unrealistic', 'optimistic', 'pessimistic',
        'positive', 'negative', 'constructive', 'destructive', 'creative', 'uncreative',
        'innovative', 'traditional', 'modern', 'ancient', 'contemporary', 'historical',
        'future', 'past', 'present', 'current', 'previous', 'next', 'following',
        'preceding', 'initial', 'final', 'ultimate', 'absolute', 'relative',
        'comparative', 'superlative', 'ordinal', 'cardinal', 'numerical', 'alphabetical',
        'chronological', 'sequential', 'random', 'systematic', 'methodical', 'organized',
        'disorganized', 'structured', 'unstructured', 'formal', 'informal', 'official',
        'unofficial', 'public', 'private', 'personal', 'impersonal', 'general',
        'specific', 'particular', 'special', 'common', 'rare', 'unique', 'typical',
        'atypical', 'normal', 'abnormal', 'regular', 'irregular', 'standard', 'non-standard'
    }
    
    # Priority 1: Known academic/technical terms (most reliable)
    academic_terms = [
        'Artificial Intelligence', 'Machine Learning', 'Deep Learning', 'Neural Networks',
        'Data Science', 'Algorithms', 'Programming', 'Python', 'Java', 'JavaScript',
        'Web Development', 'Database', 'Cloud Computing', 'Cybersecurity', 'Blockchain',
        'Robotics', 'Natural Language Processing', 'Computer Vision', 'Mathematics',
        'Statistics', 'Probability', 'Calculus', 'Algebra', 'Geometry', 'Physics',
        'Chemistry', 'Biology', 'Engineering', 'Medicine', 'Psychology', 'Sociology',
        'Economics', 'Finance', 'Marketing', 'Business', 'Introduction', 'History',
        'Foundations', 'Principles', 'Applications', 'Methods', 'Techniques',
        'Strategies', 'Analysis', 'Design', 'Implementation', 'Optimization',
        'Performance', 'Security', 'Privacy', 'Ethics', 'Management', 'Systems',
        'Search', 'Control', 'Problem', 'Solving', 'State', 'Space', 'Intelligent',
        'Heuristic', 'Characteristics', 'Unit', 'Computer', 'Science', 'Technology',
        'Internet', 'Network', 'Software', 'Hardware', 'Data', 'Information',
        'Research', 'Development', 'Testing', 'Evaluation', 'Assessment', 'Measurement'
    ]
    
    concepts = []
    
    # Find academic terms first
    for term in academic_terms:
        if term.lower() in sentence.lower():
            concepts.append(term)
    
    # Find capitalized terms (but filter out generic ones)
    capitalized_terms = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', sentence)
    for term in capitalized_terms:
        term_lower = term.lower()
        if (len(term) > 3 and 
            term_lower not in generic_words and 
            term_lower not in [c.lower() for c in concepts] and
            not any(generic in term_lower for generic in ['which', 'following', 'what', 'where', 'when', 'how'])):
            concepts.append(term)
    
    # Find multi-word technical terms
    compound_terms = re.findall(r'\b([a-z]+(?:\s+[a-z]+){2,3})\b', sentence.lower())
    for term in compound_terms:
        if (len(term.split()) >= 2 and 
            term not in generic_words and 
            term.title() not in concepts and
            len(term) > 8):  # Only include substantial compound terms
            concepts.append(term.title())
    
    # Filter single words very aggressively
    single_words = re.findall(r'\b[a-zA-Z]{6,}\b', sentence)
    for word in single_words:
        word_lower = word.lower()
        if (word_lower not in generic_words and 
            word_lower not in [c.lower() for c in concepts] and
            not word_lower.endswith(('ing', 'ly', 'ed', 'tion', 'ment', 'ness', 'ity', 'tion', 'sion', 'ance', 'ence')) and
            len(word) >= 6 and
            word.isalpha()):
            concepts.append(word.title())
    
    # Return only the best concepts
    return concepts[:4]


def generate_distractors(correct_answer, full_text):
    """
    Legacy function - kept for compatibility but not used in new MCQ generation
    """
    words = list(set(full_text.split()))

    # Clean short junk words
    words = [w for w in words if len(w) > 4]

    random.shuffle(words)

    distractors = []

    for word in words:
        if word.lower() not in correct_answer.lower():
            distractors.append(word)
        if len(distractors) == 3:
            break

    # If not enough, fallback
    while len(distractors) < 3:
        distractors.append("Alternative concept")

    return distractors