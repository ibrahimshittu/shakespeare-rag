#!/usr/bin/env python3
"""
Complete Shakespeare works downloader
Uses Kaggle CSV for plays (structured data) and Gutenberg for sonnets
"""

import pandas as pd
import json
import os
import requests
import re
from typing import Dict, Optional
from collections import defaultdict
from pathlib import Path

try:
    import kagglehub
except ImportError:
    print("Error: kagglehub not installed. Please run: pip install kagglehub")
    exit(1)


def download_plays_from_csv() -> list:
    """Download and parse plays from Kaggle CSV dataset"""

    print("Downloading Shakespeare plays from Kaggle...")
    try:
        path = kagglehub.dataset_download("kingburrito666/shakespeare-plays")
        print(f"✅ Downloaded to: {path}")
    except Exception as e:
        print(f"❌ Error downloading from Kaggle: {e}")
        print("Make sure you have Kaggle API credentials configured")
        return []

    # Find the CSV file
    csv_file = None
    for file in os.listdir(path):
        if file.endswith(".csv"):
            csv_file = os.path.join(path, file)
            break

    if not csv_file:
        print("❌ No CSV file found in downloaded dataset")
        return []

    print(f"📖 Reading CSV file: {os.path.basename(csv_file)}")

    # Read the CSV
    df = pd.read_csv(csv_file)
    print(f"✅ Loaded {len(df)} lines of Shakespeare plays")

    # Parse into structured format
    plays = parse_csv_to_plays(df)

    return plays


def parse_csv_to_plays(df: pd.DataFrame) -> list:
    """Parse CSV dataframe into structured play format"""

    plays = []

    # Group by play
    play_names = df["Play"].unique()
    print(f"\nFound {len(play_names)} plays in dataset")

    for play_name in play_names:
        if pd.isna(play_name):
            continue

        print(f"  Parsing {play_name}...")
        play_df = df[df["Play"] == play_name]

        play_data = {"title": play_name, "type": "play", "acts": []}

        # Parse acts and scenes
        current_act = None
        current_act_num = 0
        current_scene_num = 0
        scenes_dict = defaultdict(
            lambda: {"act": 0, "scene": 0, "location": "", "speeches": []}
        )

        # The CSV has a quirk where the Play column might not align with content
        # When we see "ACT I" in PlayerLine, that's the real start of the play
        play_started = False

        for _, row in play_df.iterrows():
            # Check if this is actually the start of the play
            if not play_started and pd.notna(row["PlayerLine"]):
                if "ACT I" in str(row["PlayerLine"]):
                    play_started = True

            if not play_started:
                continue

            player_line = row["PlayerLine"] if pd.notna(row["PlayerLine"]) else ""
            player = row["Player"] if pd.notna(row["Player"]) else ""

            # Check for act/scene markers or stage directions
            # Note: The CSV has misaligned Player column when plays change
            # So we check PlayerLine content regardless of Player value for structural markers
            if pd.isna(row["ActSceneLine"]) and pd.notna(row["PlayerLine"]):
                if re.match(r"^ACT\s+[IVX]+", player_line.strip(), re.IGNORECASE):
                    # New act
                    act_marker = player_line.strip()
                    act_match = re.search(r"ACT\s+([IVX]+)", act_marker, re.IGNORECASE)
                    if act_match:
                        # Convert Roman numeral to int
                        roman = act_match.group(1)
                        act_num = roman_to_int(roman)

                        current_act = act_num
                        current_act_num = max(current_act_num, act_num)
                        current_scene_num = 0

                elif re.match(r"^SCENE\s+[IVX]+", player_line.strip(), re.IGNORECASE):
                    # New scene
                    if current_act:
                        current_scene_num += 1

                        # Extract location from scene description (e.g., "SCENE I. London. The palace.")
                        location_match = re.search(
                            r"SCENE\s+[IVX]+\.\s*(.*)", player_line, re.IGNORECASE
                        )
                        if location_match:
                            location = location_match.group(1).strip()
                        else:
                            location = f"Act {current_act}, Scene {current_scene_num}"

                        # Initialize scene in acts structure
                        scene_key = (current_act, current_scene_num)
                        scenes_dict[scene_key]["act"] = current_act
                        scenes_dict[scene_key]["scene"] = current_scene_num
                        scenes_dict[scene_key]["location"] = (
                            location[:200]
                            if location
                            else f"Act {current_act}, Scene {current_scene_num}"
                        )

                elif re.match(
                    r"^(Enter|Exit|Exeunt|\[)", player_line.strip(), re.IGNORECASE
                ):
                    # Stage direction
                    if current_act and current_scene_num > 0:
                        scene_key = (current_act, current_scene_num)
                        scenes_dict[scene_key]["speeches"].append(
                            {"speaker": "Stage Direction", "text": player_line.strip()}
                        )

            # Regular dialogue line - has ActSceneLine which means it's actual dialogue
            elif (
                pd.notna(row["ActSceneLine"])
                and pd.notna(row["Player"])
                and pd.notna(row["PlayerLine"])
            ):
                if current_act and current_scene_num > 0:
                    scene_key = (current_act, current_scene_num)

                    # Group consecutive lines by the same speaker
                    if (
                        scenes_dict[scene_key]["speeches"]
                        and scenes_dict[scene_key]["speeches"][-1]["speaker"] == player
                    ):
                        # Continue existing speech
                        scenes_dict[scene_key]["speeches"][-1]["text"] += (
                            " " + player_line
                        )
                    else:
                        # New speech
                        scenes_dict[scene_key]["speeches"].append(
                            {"speaker": player, "text": player_line}
                        )

        # Build acts structure from scenes
        for act_num in range(1, current_act_num + 1):
            act_data = {"act": act_num, "scenes": []}

            # Add all scenes for this act
            for scene_num in range(1, 30):  # Check up to 30 scenes per act
                scene_key = (act_num, scene_num)
                if scene_key in scenes_dict and scenes_dict[scene_key]["speeches"]:
                    # Limit speech text length
                    for speech in scenes_dict[scene_key]["speeches"]:
                        if len(speech["text"]) > 2000:
                            speech["text"] = speech["text"][:2000] + "..."
                    act_data["scenes"].append(scenes_dict[scene_key])

            if act_data["scenes"]:
                play_data["acts"].append(act_data)

        if play_data["acts"]:
            plays.append(play_data)

    return plays


def download_sonnets() -> Optional[Dict]:
    """Download and parse sonnets from Project Gutenberg"""

    print("\nDownloading Sonnets from Project Gutenberg...")
    sonnets_url = "https://www.gutenberg.org/files/1041/1041-0.txt"

    try:
        response = requests.get(sonnets_url, timeout=30)
        if response.status_code == 200:
            print("✅ Downloaded sonnets")
            sonnets_data = parse_sonnets(response.text)
            if sonnets_data:
                print(f"✅ Parsed {len(sonnets_data['poems'])} sonnets")
                return sonnets_data
        else:
            print(f"❌ Failed to download sonnets: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Error downloading sonnets: {e}")

    return None


def parse_sonnets(text: str) -> Optional[Dict]:
    """Parse sonnets from Gutenberg text"""

    # Clean Gutenberg headers/footers
    text = clean_gutenberg_text(text)

    sonnets_data = {"title": "The Sonnets", "type": "poetry", "poems": []}

    # Find individual sonnets - they're numbered with Roman numerals
    # Pattern: Roman numeral alone on a line, followed by 14 lines
    sonnet_pattern = r"\n\s*([IVXLC]+)\s*\n\s*\n((?:[^\n]+\n){12,16})"
    matches = list(re.finditer(sonnet_pattern, text, re.MULTILINE))

    # Also try Arabic numerals
    if len(matches) < 100:
        sonnet_pattern = r"\n\s*(\d{1,3})\s*\n\s*\n((?:[^\n]+\n){12,16})"
        matches.extend(re.finditer(sonnet_pattern, text, re.MULTILINE))

    # Process matches
    seen_numbers = set()
    for match in matches:
        num_str = match.group(1)
        poem_text = match.group(2).strip()

        # Convert to number
        try:
            if num_str.isdigit():
                sonnet_num = int(num_str)
            else:
                sonnet_num = roman_to_int(num_str)

            # Shakespeare wrote 154 sonnets
            if 1 <= sonnet_num <= 154 and sonnet_num not in seen_numbers:
                seen_numbers.add(sonnet_num)

                # Clean and format
                lines = [l.strip() for l in poem_text.split("\n") if l.strip()]

                # Sonnets are typically 14 lines
                if 12 <= len(lines) <= 16:
                    sonnets_data["poems"].append(
                        {
                            "title": f"Sonnet {sonnet_num}",
                            "number": sonnet_num,
                            "text": "\n".join(lines[:14]),
                        }
                    )
        except:
            continue

    # Sort sonnets by number
    sonnets_data["poems"].sort(key=lambda x: x.get("number", 999))

    # If we didn't find enough sonnets with the pattern, try another approach
    if len(sonnets_data["poems"]) < 100:
        # Look for sonnets marked differently
        sonnets_data["poems"] = []

        # Split by "Sonnet" markers
        parts = re.split(r"\n\s*(?:Sonnet\s+)?([IVXLC]+|\d+)\s*\n", text)

        for i in range(1, len(parts), 2):
            if i + 1 < len(parts):
                num_str = parts[i]
                poem_text = parts[i + 1]

                try:
                    if num_str.isdigit():
                        sonnet_num = int(num_str)
                    else:
                        sonnet_num = roman_to_int(num_str)

                    if 1 <= sonnet_num <= 154:
                        lines = [l.strip() for l in poem_text.split("\n") if l.strip()][
                            :14
                        ]
                        if len(lines) >= 12:
                            sonnets_data["poems"].append(
                                {
                                    "title": f"Sonnet {sonnet_num}",
                                    "number": sonnet_num,
                                    "text": "\n".join(lines),
                                }
                            )
                except:
                    continue

        sonnets_data["poems"].sort(key=lambda x: x.get("number", 999))

    return sonnets_data if sonnets_data["poems"] else None


def clean_gutenberg_text(text: str) -> str:
    """Remove Gutenberg headers/footers"""

    # Remove header
    start_markers = ["*** START OF", "***START OF", "*END*THE SMALL PRINT!"]
    for marker in start_markers:
        idx = text.find(marker)
        if idx != -1:
            text = text[idx + len(marker) :]
            # Skip to next line
            text = text[text.find("\n") + 1 :]
            break

    # Remove footer
    end_markers = ["*** END OF", "***END OF", "End of the Project Gutenberg"]
    for marker in end_markers:
        idx = text.find(marker)
        if idx != -1:
            text = text[:idx]
            break

    return text


def roman_to_int(roman: str) -> int:
    """Convert Roman numeral to integer"""
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    prev_value = 0

    for char in reversed(roman.upper()):
        value = values.get(char, 0)
        if value < prev_value:
            total -= value
        else:
            total += value
        prev_value = value

    return total


def main():
    """Main function"""
    # Use absolute path relative to the backend directory
    backend_dir = Path(__file__).parent.parent
    output_dir = backend_dir / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "shakespeare_complete.json"

    # Check existing file
    if output_file.exists():
        print(f"Shakespeare data already exists: {output_file}")
        print("To re-download, delete the file first.")
        return

    print("=" * 60)
    print("Shakespeare - Complete Works Download")
    print("=" * 60)
    print()

    works_data = {
        "source": "Kaggle CSV (plays) + Project Gutenberg (sonnets)",
        "url": "https://www.kaggle.com/datasets/kingburrito666/shakespeare-plays",
        "works": [],
    }

    # Download plays from CSV
    plays = download_plays_from_csv()
    if plays:
        works_data["works"].extend(plays)
        print(f"\n✅ Loaded {len(plays)} plays from CSV")

    # Download sonnets from Gutenberg
    sonnets = download_sonnets()
    if sonnets:
        works_data["works"].append(sonnets)
        print(f"✅ Added sonnets collection")

    if not works_data["works"]:
        print("\n❌ No data successfully downloaded")
        return

    # Save to JSON
    with open(str(output_file), "w", encoding="utf-8") as f:
        json.dump(works_data, f, indent=2, ensure_ascii=False)

    # Print statistics
    print("\n" + "=" * 60)
    print("Download Complete - Summary")
    print("=" * 60)

    play_count = sum(1 for w in works_data["works"] if w["type"] == "play")
    poetry_count = sum(1 for w in works_data["works"] if w["type"] == "poetry")
    sonnet_count = 0
    total_acts = 0
    total_scenes = 0
    total_speeches = 0

    for work in works_data["works"]:
        if work["type"] == "play":
            total_acts += len(work.get("acts", []))
            for act in work.get("acts", []):
                total_scenes += len(act.get("scenes", []))
                for scene in act.get("scenes", []):
                    total_speeches += len(scene.get("speeches", []))
        elif work["title"] == "The Sonnets":
            sonnet_count = len(work.get("poems", []))

    print(f"📚 Total works: {len(works_data['works'])}")
    print(f"🎭 Plays: {play_count}")
    print(f"📜 Sonnets: {sonnet_count}")
    print(f"📖 Poetry collections: {poetry_count}")
    print(f"\nPlay Statistics:")
    print(f"  Acts: {total_acts}")
    print(f"  Scenes: {total_scenes}")
    print(f"  Speeches: {total_speeches}")

    print(f"\n✅ Saved to: {output_file}")
    print(f"📊 File size: {output_file.stat().st_size:,} bytes")

    # List all works
    print("\n📚 Works included:")
    for work in sorted(works_data["works"], key=lambda x: x["title"]):
        if work["type"] == "play":
            acts = len(work.get("acts", []))
            scenes = sum(len(act.get("scenes", [])) for act in work.get("acts", []))
            print(f"  - {work['title']}: {acts} acts, {scenes} scenes")
        else:
            poems = len(work.get("poems", []))
            print(f"  - {work['title']}: {poems} poems")


if __name__ == "__main__":
    main()
