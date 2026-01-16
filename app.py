# ============================================================
# YouTube Script to GIF Recommender
# A Streamlit app that takes a YouTube script and displays
# relevant GIFs for each sentence using GIPHY API
# ============================================================

# ============================================================
# IMPORTS
# ============================================================
import streamlit as st
import requests
import string
import nltk
from collections import Counter

# ============================================================
# NLTK RESOURCE DOWNLOADS
# Automatically download required NLTK data files
# ============================================================
@st.cache_resource
def download_nltk_resources():
    """Download required NLTK resources (only runs once)"""
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt_tab', quiet=True)

# Download NLTK resources at startup
download_nltk_resources()

# Import NLTK modules after download
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

# ============================================================
# CONFIGURATION
# ============================================================
# GIPHY API Key - Replace with your own API key from https://developers.giphy.com/
import streamlit as st

GIPHY_API_KEY = st.secrets["GIPHY_API_KEY"]


# GIPHY API endpoint for searching GIFs
GIPHY_SEARCH_URL = "https://api.giphy.com/v1/gifs/search"

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def extract_keyword(sentence):
    """
    Extract the most important keyword from a sentence.
    
    Process:
    1. Tokenize the sentence into words
    2. Convert all words to lowercase
    3. Remove punctuation
    4. Remove English stopwords
    5. Select the most frequent remaining word as the keyword
    
    Args:
        sentence (str): The input sentence to process
        
    Returns:
        str or None: The extracted keyword, or None if no valid keyword found
    """
    # Get English stopwords
    stop_words = set(stopwords.words('english'))
    
    # Tokenize the sentence into words
    words = word_tokenize(sentence)
    
    # Process words: lowercase, remove punctuation, remove stopwords
    filtered_words = []
    for word in words:
        # Convert to lowercase
        word_lower = word.lower()
        
        # Skip if word is only punctuation
        if word_lower in string.punctuation:
            continue
        
        # Remove punctuation from word
        word_clean = word_lower.strip(string.punctuation)
        
        # Skip empty words or stopwords
        if not word_clean or word_clean in stop_words:
            continue
        
        # Skip very short words (likely not meaningful)
        if len(word_clean) < 2:
            continue
            
        filtered_words.append(word_clean)
    
    # If no valid words remain, return None
    if not filtered_words:
        return None
    
    # Count word frequencies and get the most common one
    word_counts = Counter(filtered_words)
    most_common_word = word_counts.most_common(1)[0][0]
    
    return most_common_word


def fetch_gifs(keyword, limit=10):
    """
    Fetch multiple GIFs from GIPHY API using the given keyword.
    
    Args:
        keyword (str): The search keyword for finding relevant GIFs
        limit (int): Number of GIFs to fetch (default: 10)
        
    Returns:
        list: List of GIF URLs, or empty list if not found or error occurred
    """
    # Return empty list if no keyword provided
    if not keyword:
        return []
    
    try:
        # Set up API request parameters
        params = {
            "api_key": GIPHY_API_KEY,
            "q": keyword,
            "limit": limit,  # Fetch multiple GIFs per keyword
            "rating": "g"  # Keep it family-friendly
        }
        
        # Make the API request
        response = requests.get(GIPHY_SEARCH_URL, params=params, timeout=10)
        
        # Check if request was successful
        if response.status_code != 200:
            st.error(f"API request failed for keyword: {keyword} (Status: {response.status_code})")
            st.error(f"Response: {response.text}")
            return None
        
        # Parse the JSON response
        data = response.json()
        
        # Check for API error message
        if "message" in data and data.get("meta", {}).get("status") != 200:
            st.error(f"GIPHY API Error: {data.get('message')}")
            return None
        
        # Check if we got any results
        if not data.get("data") or len(data["data"]) == 0:
            return []
        
        # Extract GIF URLs from all results (using fixed_height for consistent sizing)
        gif_urls = []
        for gif_data in data["data"]:
            images = gif_data.get("images", {})
            
            # Try fixed_height first, then downsized, then original
            gif_url = None
            if "fixed_height" in images and images["fixed_height"].get("url"):
                gif_url = images["fixed_height"]["url"]
            elif "downsized" in images and images["downsized"].get("url"):
                gif_url = images["downsized"]["url"]
            elif "original" in images and images["original"].get("url"):
                gif_url = images["original"]["url"]
            
            if gif_url:
                gif_urls.append(gif_url)
        
        return gif_urls
        
    except requests.exceptions.RequestException as e:
        # Handle network errors gracefully
        st.warning(f"Network error while fetching GIFs for '{keyword}': {str(e)}")
        return []
    except Exception as e:
        # Handle any other unexpected errors
        st.warning(f"Error fetching GIFs for '{keyword}': {str(e)}")
        return []


def process_script(script_text, gifs_per_keyword=10):
    """
    Process the entire script and return sentences with their GIFs.
    
    Args:
        script_text (str): The full YouTube script text
        gifs_per_keyword (int): Number of GIFs to fetch per keyword (default: 10)
        
    Returns:
        list: List of tuples containing (sentence, keyword, gif_urls)
    """
    results = []
    
    # Split the script into sentences using NLTK
    sentences = sent_tokenize(script_text)
    
    # Process each sentence
    for sentence in sentences:
        # Skip empty or very short sentences
        if not sentence.strip() or len(sentence.strip()) < 3:
            continue
        
        # Extract keyword from sentence
        keyword = extract_keyword(sentence)
        
        # Fetch multiple GIFs for the keyword
        gif_urls = fetch_gifs(keyword, limit=gifs_per_keyword) if keyword else []
        
        # Add to results
        results.append((sentence.strip(), keyword, gif_urls))
    
    return results


# ============================================================
# STREAMLIT UI
# ============================================================

def main():
    """Main function to run the Streamlit app"""
    
    # Set page configuration
    st.set_page_config(
        page_title="YouTube Script to GIF Recommender",
        page_icon="🎬",
        layout="centered"
    )
    
    # Display app title
    st.title("🎬 YouTube Script → GIF Recommender")
    
    # Add a brief description
    st.markdown("""
    Paste your YouTube video script below, and this app will automatically 
    find relevant GIFs for each sentence to make your content more engaging!
    """)
    
    # Add a divider
    st.divider()
    
    # Check if API key is configured
    if GIPHY_API_KEY == "PASTE_YOUR_API_KEY_HERE":
        st.warning("⚠️ Please configure your GIPHY API key in the app.py file!")
        st.info("Get your free API key at: https://developers.giphy.com/")
    
    # Text area for script input
    script_input = st.text_area(
        label="📝 Paste your YouTube script here:",
        height=200,
        placeholder="Enter your video script here...\n\nExample:\nHey everyone! Welcome back to my channel. Today we're going to learn about cooking amazing pasta. First, we need to boil some water. Then we add the pasta and wait for it to cook."
    )
    
    # Generate GIFs button
    if st.button("🎯 Generate GIFs", type="primary", use_container_width=True):
        
        # Handle empty input
        if not script_input or not script_input.strip():
            st.warning("⚠️ Please enter a script before generating GIFs!")
            return
        
        # Check API key
        if GIPHY_API_KEY == "PASTE_YOUR_API_KEY_HERE":
            st.error("❌ Cannot fetch GIFs without a valid GIPHY API key!")
            return
        
        # Show processing spinner
        with st.spinner("🔄 Processing your script and fetching GIFs..."):
            # Process the script
            results = process_script(script_input)
        
        # Check if we got any results
        if not results:
            st.warning("No sentences found in the script. Please try a longer text.")
            return
        
        # Display results
        st.divider()
        st.subheader("📺 Your Script with GIFs")
        st.markdown("---")
        
        # Display each sentence with its GIFs
        for i, (sentence, keyword, gif_urls) in enumerate(results, 1):
            # Create a container for each sentence-GIFs pair
            with st.container():
                # Display sentence number and text
                st.markdown(f"**Sentence {i}:**")
                st.write(sentence)
                
                # Display the keyword used (for transparency)
                if keyword:
                    st.caption(f"🔑 Keyword: *{keyword}*")
                
                # Display GIFs in a grid layout if available
                if gif_urls:
                    st.write(f"📸 Found {len(gif_urls)} GIFs:")
                    
                    # Create a grid with 5 columns for displaying GIFs
                    cols = st.columns(5)
                    for idx, gif_url in enumerate(gif_urls):
                        with cols[idx % 5]:
                            st.image(gif_url, use_container_width=True)
                else:
                    st.info("No GIFs found for this sentence.")
                
                # Add spacing between entries
                st.markdown("---")
        
        # Count total GIFs fetched
        total_gifs = sum(len(gif_urls) for _, _, gif_urls in results)
        st.success(f"✅ Processed {len(results)} sentences with {total_gifs} GIFs!")


# ============================================================
# RUN THE APP
# ============================================================
if __name__ == "__main__":
    main()
