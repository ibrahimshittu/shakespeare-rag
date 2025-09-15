import requests
from bs4 import BeautifulSoup
import json
import os
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin


class ShakespeareScraper:
    def __init__(self, base_url: str = "https://shakespeare.mit.edu/"):
        self.base_url = base_url
        self.session = requests.Session()
        self.works = {}
        
    def get_all_works(self) -> Dict[str, str]:
        """Get list of all Shakespeare works with their URLs"""
        print("Fetching list of Shakespeare works...")
        response = self.session.get(self.base_url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        works = {}
        
        # Find all play links
        for link in soup.find_all('a'):
            href = link.get('href', '')
            text = link.get_text().strip()
            
            # Filter for play links
            if href and not href.startswith('http') and '/' in href and text:
                if any(keyword in text.lower() for keyword in ['tragedy', 'comedy', 'history']):
                    continue
                if href.endswith('/index.html'):
                    play_name = text
                    play_url = urljoin(self.base_url, href)
                    works[play_name] = play_url
                    
        # Add Poetry separately
        works["Poetry"] = urljoin(self.base_url, "Poetry/index.html")
        
        return works
    
    def scrape_play(self, play_url: str, play_name: str) -> Dict:
        """Scrape a single play"""
        print(f"Scraping {play_name}...")
        
        play_data = {
            "title": play_name,
            "type": "play",
            "acts": [],
            "url": play_url
        }
        
        # Get the play's main page
        response = self.session.get(play_url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all scene links
        scene_links = []
        for link in soup.find_all('a'):
            href = link.get('href', '')
            if href and '.html' in href and 'scene' in href.lower():
                scene_url = urljoin(play_url, href)
                scene_links.append(scene_url)
        
        # Remove duplicates and sort
        scene_links = sorted(list(set(scene_links)))
        
        current_act = None
        current_act_data = None
        
        for scene_url in scene_links:
            scene_data = self.scrape_scene(scene_url)
            if scene_data:
                # Determine act from scene data
                act_num = scene_data.get('act', 1)
                
                if current_act != act_num:
                    if current_act_data:
                        play_data['acts'].append(current_act_data)
                    current_act = act_num
                    current_act_data = {
                        "act": act_num,
                        "scenes": []
                    }
                
                if current_act_data:
                    current_act_data['scenes'].append(scene_data)
        
        # Add the last act
        if current_act_data:
            play_data['acts'].append(current_act_data)
        
        return play_data
    
    def scrape_scene(self, scene_url: str) -> Optional[Dict]:
        """Scrape a single scene"""
        try:
            response = self.session.get(scene_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract act and scene from title
            title = soup.find('title')
            title_text = title.get_text() if title else ""
            
            act_num = 1
            scene_num = 1
            
            if "Act " in title_text:
                parts = title_text.split("Act ")
                if len(parts) > 1:
                    act_scene = parts[1].split(",")[0]
                    if "Scene" in act_scene:
                        act_part, scene_part = act_scene.split("Scene")
                        try:
                            act_num = self._roman_to_int(act_part.strip())
                            scene_num = self._roman_to_int(scene_part.strip())
                        except:
                            pass
            
            scene_data = {
                "act": act_num,
                "scene": scene_num,
                "location": "",
                "speeches": []
            }
            
            # Find the main content
            content = soup.find('blockquote') or soup.find('body')
            if not content:
                return None
            
            current_speaker = None
            current_text = []
            
            for element in content.descendants:
                if element.name == 'h3':
                    # Scene location/title
                    scene_data['location'] = element.get_text().strip()
                elif element.name == 'b':
                    # New speaker
                    if current_speaker and current_text:
                        scene_data['speeches'].append({
                            "speaker": current_speaker,
                            "text": '\n'.join(current_text).strip()
                        })
                    current_speaker = element.get_text().strip()
                    current_text = []
                elif element.name == 'a' and element.get('name'):
                    # Speech anchor - collect following text
                    if element.next_sibling:
                        text = str(element.next_sibling).strip()
                        if text and current_speaker:
                            current_text.append(text)
                elif element.name == 'i':
                    # Stage direction
                    stage_direction = f"[{element.get_text().strip()}]"
                    if current_speaker:
                        current_text.append(stage_direction)
                    else:
                        scene_data['speeches'].append({
                            "speaker": "STAGE DIRECTION",
                            "text": stage_direction
                        })
            
            # Add the last speech
            if current_speaker and current_text:
                scene_data['speeches'].append({
                    "speaker": current_speaker,
                    "text": '\n'.join(current_text).strip()
                })
            
            return scene_data
            
        except Exception as e:
            print(f"Error scraping scene {scene_url}: {e}")
            return None
    
    def scrape_sonnets(self) -> Dict:
        """Scrape all sonnets"""
        print("Scraping sonnets...")
        sonnets_data = {
            "title": "Sonnets",
            "type": "poetry",
            "poems": []
        }
        
        poetry_url = urljoin(self.base_url, "Poetry/index.html")
        response = self.session.get(poetry_url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find sonnet links
        for link in soup.find_all('a'):
            href = link.get('href', '')
            text = link.get_text().strip()
            
            if 'sonnet' in href.lower() and href.endswith('.html'):
                sonnet_url = urljoin(poetry_url, href)
                sonnet_data = self.scrape_sonnet(sonnet_url, text)
                if sonnet_data:
                    sonnets_data['poems'].append(sonnet_data)
        
        return sonnets_data
    
    def scrape_sonnet(self, sonnet_url: str, sonnet_title: str) -> Optional[Dict]:
        """Scrape a single sonnet"""
        try:
            response = self.session.get(sonnet_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract sonnet text
            content = soup.find('blockquote') or soup.find('body')
            if not content:
                return None
            
            # Get all text, preserving line breaks
            lines = []
            for element in content.descendants:
                if element.name == 'br':
                    lines.append('\n')
                elif isinstance(element, str):
                    text = element.strip()
                    if text:
                        lines.append(text)
            
            sonnet_text = ''.join(lines).strip()
            
            return {
                "title": sonnet_title,
                "text": sonnet_text,
                "url": sonnet_url
            }
            
        except Exception as e:
            print(f"Error scraping sonnet {sonnet_url}: {e}")
            return None
    
    def _roman_to_int(self, roman: str) -> int:
        """Convert Roman numerals to integers"""
        roman_map = {
            'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5,
            'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10
        }
        return roman_map.get(roman.upper(), 1)
    
    def scrape_all(self, output_dir: str = "../data/raw"):
        """Scrape all Shakespeare works"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Get list of works
        works = self.get_all_works()
        print(f"Found {len(works)} works to scrape")
        
        all_data = {
            "source": "MIT Shakespeare",
            "url": self.base_url,
            "works": []
        }
        
        # Scrape each play
        for play_name, play_url in works.items():
            if play_name == "Poetry":
                # Handle sonnets separately
                sonnets_data = self.scrape_sonnets()
                all_data['works'].append(sonnets_data)
            else:
                play_data = self.scrape_play(play_url, play_name)
                all_data['works'].append(play_data)
            
            # Be respectful with rate limiting
            time.sleep(1)
        
        # Save to JSON
        output_file = os.path.join(output_dir, "shakespeare_complete.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)
        
        print(f"Scraping complete! Data saved to {output_file}")
        
        # Print statistics
        total_plays = sum(1 for w in all_data['works'] if w['type'] == 'play')
        total_sonnets = sum(len(w['poems']) for w in all_data['works'] if w['type'] == 'poetry')
        print(f"Scraped {total_plays} plays and {total_sonnets} sonnets")
        
        return all_data


if __name__ == "__main__":
    scraper = ShakespeareScraper()
    scraper.scrape_all()