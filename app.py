import streamlit as st
import json
import requests
import re
from typing import Dict, List, Any
from urllib.parse import quote_plus

# Set page configuration
st.set_page_config(
    page_title="Pathfinder AI - Your Personal Career Mentor",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state variables
if 'user_data' not in st.session_state:
    st.session_state.user_data = {}
if 'career_plan' not in st.session_state:
    st.session_state.career_plan = None
if 'submitted_project' not in st.session_state:
    st.session_state.submitted_project = None
if 'project_feedback' not in st.session_state:
    st.session_state.project_feedback = None

# API configuration (using OpenRouter)
API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = st.secrets.get("OPENROUTER_API_KEY", "your-api-key-here")

def call_ai_api(prompt: str, system_message: str = "") -> str:
    """Call the OpenRouter API with the given prompt"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": prompt})
    
    payload = {
        "model": "mistralai/mistral-7b-instruct",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 4096 # Increased max_tokens for more detailed plans
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=45) # Increased timeout
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        st.error(f"Error calling AI API: {str(e)}")
        return ""

def generate_career_plan(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a personalized career plan based on user data"""
    
    # --- CHANGE #1: MODIFIED THE PROMPT ---
    # We now ask for a 'name' instead of a 'url' to prevent the AI from inventing links.
    prompt = f"""
    Based on the following user profile, generate a detailed, personalized career plan:
    
    Experience Level: {user_data['experience_level']}
    Interests: {', '.join(user_data['interests'])}
    Skills: {', '.join(user_data['skills'])}
    
    Please provide a JSON response with the following structure:
    {{
        "niche_role": "A specific, niche career role that combines the user's interests and skills",
        "role_description": "A detailed description of what this role entails and why it's a good fit",
        "roadmap": [
            {{
                "phase": "Phase name",
                "topics": ["Topic 1", "Topic 2"],
                "resources": [
                    {{
                        "type": "book|platform|gamified",
                        "name": "The specific name of a real, well-known resource (e.g., 'Automate the Boring Stuff with Python' or 'freeCodeCamp YouTube Channel')",
                        "description": "Brief description of why this resource is helpful"
                    }}
                ]
            }}
        ],
        "projects": [
            {{
                "name": "Project name",
                "description": "Project description",
                "difficulty": "beginner|intermediate|advanced"
            }}
        ]
    }}
    
    For the roadmap, create {3 if user_data['experience_level'] == 'Beginner' else 2} phases that are 
    appropriate for a {user_data['experience_level'].lower()} level. Include at least 2 resources per phase.
    """
    
    system_message = "You are a career guidance expert. Provide specific, actionable advice. Always respond with valid JSON."
    
    response = call_ai_api(prompt, system_message)
    
    if not response:
        return None

    try:
        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        else:
            # If regex fails, try to load the whole response, it might be clean JSON
            return json.loads(response)
    except json.JSONDecodeError:
        st.error("Failed to parse AI response. The AI returned text that was not in the correct JSON format.")
        st.text("Raw AI Response:")
        st.code(response)
        return None

def review_project(project_description: str, user_data: Dict[str, Any]) -> str:
    """Generate expert feedback for a submitted project"""
    prompt = f"""
    Review the following project submission from a {user_data['experience_level'].lower()} level student 
    interested in {', '.join(user_data['interests'])} with skills in {', '.join(user_data['skills'])}.
    
    Project Description:
    {project_description}
    
    As a senior tech lead with 10+ years of experience, provide:
    1. A structured evaluation of the project's problem-solving approach
    2. An assessment of the technical implementation
    3. Feedback on creativity and originality
    4. A clear verdict: either "Reinforce Fundamentals" or "Advance to the Next Level"
    5. Specific, actionable advice for improvement
    
    Be constructive but honest in your feedback.
    """
    
    system_message = "You are a senior tech lead with 10+ years of experience. Provide detailed, constructive feedback on technical projects."
    
    return call_ai_api(prompt, system_message)

# UI Components
def render_sidebar():
    """Render the sidebar with user input form"""
    with st.sidebar:
        st.title("🧭 Your Profile")
        
        with st.form("user_profile"):
            experience_level = st.selectbox(
                "Experience Level",
                ["Beginner", "Intermediate"],
                help="Select your current experience level"
            )
            
            interests = st.text_input(
                "Your Interests/Hobbies",
                help="Enter your interests separated by commas (e.g., gaming, data analysis, AI)"
            )
            
            skills = st.text_input(
                "Your Current Skills",
                help="Enter your skills separated by commas (e.g., Python, JavaScript, data visualization)"
            )
            
            submitted = st.form_submit_button("Generate Career Plan")
            
            if submitted:
                interests_list = [i.strip() for i in interests.split(",") if i.strip()]
                skills_list = [s.strip() for s in skills.split(",") if s.strip()]
                
                if not interests_list or not skills_list:
                    st.error("Please provide at least one interest and one skill")
                    return
                
                st.session_state.user_data = {
                    "experience_level": experience_level,
                    "interests": interests_list,
                    "skills": skills_list
                }
                
                with st.spinner("Generating your personalized career plan..."):
                    st.session_state.career_plan = generate_career_plan(st.session_state.user_data)

def render_main_content():
    """Render the main content area"""
    st.title("Pathfinder AI")
    st.subheader("Your Personal Career Acceleration Platform")
    
    if not st.session_state.user_data:
        st.info("👈 Please fill out your profile in the sidebar to get started")
        return
    
    if not st.session_state.career_plan:
        # Don't show an error unless the button has been pressed and failed
        if st.session_state.user_data:
             st.warning("Awaiting plan generation. Please click the button in the sidebar.")
        return
    
    plan = st.session_state.career_plan
    st.header(f"Your Recommended Role: {plan.get('niche_role', 'N/A')}")
    st.write(plan.get('role_description', ''))
    
    st.header("📚 Your Learning Roadmap")
    for i, phase in enumerate(plan.get('roadmap', []), 1):
        with st.expander(f"Phase {i}: {phase.get('phase', 'N/A')}"):
            st.subheader("Topics to Cover")
            for topic in phase.get('topics', []):
                st.write(f"- {topic}")
            
            st.subheader("Recommended Resources")
            for resource in phase.get('resources', []):
                emoji = "📚" if resource.get('type') == 'book' else "💻" if resource.get('type') == 'platform' else "🎮"
                
                # --- CHANGE #2: INTELLIGENTLY BUILD A WORKING SEARCH LINK ---
                resource_name = resource.get('name', 'Unknown Resource')
                # We use quote_plus to safely format the name for a URL
                search_query = quote_plus(resource_name)
                search_url = f"https://www.google.com/search?q={search_query}"
                
                st.write(f"{emoji} **{resource_name}** - {resource.get('description', '')}")
                st.write(f"🔗 [Search for this resource]({search_url})")
    
    st.header("🚀 Recommended Projects")
    for project in plan.get('projects', []):
        with st.expander(f"{project.get('name', 'N/A')} ({project.get('difficulty', 'N/A').capitalize()})"):
            st.write(project.get('description', ''))
    
    st.header("🔍 Get Expert Feedback on Your Projects")
    project_desc = st.text_area(
        "Describe your completed project or paste a link to your code repository:",
        height=150,
        placeholder="Describe what you built, technologies used, challenges faced, etc."
    )
    
    if st.button("Submit for Review"):
        if project_desc:
            with st.spinner("Getting expert feedback..."):
                feedback = review_project(project_desc, st.session_state.user_data)
                st.session_state.project_feedback = feedback
                st.session_state.submitted_project = project_desc
        else:
            st.error("Please provide a project description")
    
    if st.session_state.project_feedback:
        st.subheader("Expert Feedback")
        st.markdown(st.session_state.project_feedback)

# Main app execution
def main():
    render_sidebar()
    render_main_content()

if __name__ == "__main__":
    main()