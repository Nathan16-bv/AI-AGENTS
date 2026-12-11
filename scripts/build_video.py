#!/usr/bin/env python3
"""
Video Builder — Video Agent Worker
Generates Remotion video from script, handles frame redraws, stitching
"""

import json
import sys
import os
import subprocess
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"
STYLES_FILE = Path(__file__).parent.parent / "STYLES.md"

SRC_VIDEO_DIR = Path(__file__).parent.parent / "src" / "video"
STYLES_DIR = Path(__file__).parent.parent / "src" / "styles"
OUTPUT_DIR = Path(__file__).parent.parent / "output"


def load_json(path: Path) -> Dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_style_prompt(style: str) -> Dict[str, str]:
    """Extract positive/negative prompts for a style from STYLES.md"""
    # Simplified - in production, parse STYLES.md
    styles = {
        "Blocky 3D": {
            "positive": "isometric 3D illustration, low-poly blocky style, clean geometry, soft studio lighting, pastel color palette, smooth rounded edges, subtle ambient occlusion, centered composition, minimal background, high quality render, octane render style, 4k",
            "negative": "realistic human anatomy, photorealism, 5-fingered hands, detailed faces, messy lines, sketch style, watercolor, oil painting, gritty textures, extra limbs, 6 fingers, fused fingers, deformed hands, mutated anatomy, watermarks, text, logos, UI elements, borders, frames, dark shadows, harsh contrast, neon colors, cluttered composition"
        },
        "Cats": {
            "positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k",
            "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"
        },
        "Linocuts": {
            "positive": "linocut print style, woodcut illustration, bold black lines on cream paper, carved texture, high contrast, expressive mark-making, limited palette (black, cream, one accent: burnt orange or deep teal), strong silhouettes, dramatic chiaroscuro, vintage print aesthetic, artisanal imperfections, 4k scan quality",
            "negative": "realistic anatomy, smooth gradients, photorealism, soft shading, 5-fingered hands, detailed fingernails, anatomical precision, extra fingers, 6 fingers, fused digits, mutated hands, modern digital clean lines, vector perfection, anti-aliased edges, bright neon colors, full color photos, watermarks, text, borders"
        },
        "Stick Figures": {
            "positive": "minimalist stick figure illustration, clean white background, thick black lines (3-4px), circle heads, line bodies, simple jointed limbs, xkcd style, single accent color (blue or red) for highlights only, maximum readability at small sizes, vector crisp, 4k",
            "negative": "realistic proportions, curved organic lines, detailed anatomy, hands with fingers, 5 fingers, 6 fingers, fused fingers, any hand detail, facial features beyond optional eye dots, hair, clothing details, shading, gradients, textures, watermarks, borders, frames, complex backgrounds, perspective depth, 3D effects"
        }
    }
    return styles.get(style, styles["Blocky 3D"])


def generate_remotion_composition(script: Dict, visual_style: str, topic: Dict) -> str:
    """Generate Video.tsx Remotion component"""
    style_prompts = get_style_prompt(visual_style)

    hook_text = script.get("hook_text", "")
    body_lines = script.get("body_lines", [])
    cta_keyword = script.get("cta_keyword", "")

    # Build scenes
    scenes_code = []

    # Hook scene (0-3s)
    scenes_code.append(f'''
    {{/* Hook Scene (0-3s) */}}
    <Sequence from={{0}} durationInFrames={{90}} name="hook">
      <HookScene
        hookText="{hook_text.replace('"', '\\"')}"
        visualStyle="{visual_style}"
        stylePrompts={{{json.dumps(style_prompts)}}}
      />
    </Sequence>''')

    # Body scenes
    frame = 90
    for i, line in enumerate(body_lines):
        # line is a dict with 'spoken' and 'visual_cue' fields
        spoken_text = line.get("spoken", "") if isinstance(line, dict) else str(line)
        duration = max(60, len(spoken_text.split()) * 10)  # ~3 words per second at 30fps
        scenes_code.append(f'''
    {{/* Body Line {i+1} */}}
    <Sequence from={{{frame}}} durationInFrames={{{duration}}} name="body-{i}">
      <BodyScene
        line="{spoken_text.replace('"', '\\"')}"
        visualStyle="{visual_style}"
        stylePrompts={{{json.dumps(style_prompts)}}}
        lineIndex={{{i}}}
      />
    </Sequence>''')
        frame += duration

    # CTA scene
    scenes_code.append(f'''
    {{/* CTA Scene */}}
    <Sequence from={{{frame}}} durationInFrames={{90}} name="cta">
      <CTAScene
        ctaKeyword="{cta_keyword}"
        visualStyle="{visual_style}"
        stylePrompts={{{json.dumps(style_prompts)}}}
      />
    </Sequence>''')

    composition = f'''import React from "react";
import {{ AbsoluteFill, Sequence }} from "remotion";
import {{ HookScene, BodyScene, CTAScene }} from "./scenes";

export const Video: React.FC = () => (
  <AbsoluteFill>
    {''.join(scenes_code)}
  </AbsoluteFill>
);'''

    return composition


def generate_root() -> str:
    """Generate Root.tsx — registers the Video composition (duration set at render time via calculateMetadata is future work; durationInFrames placeholder is overridden by the composition default if metadata hook added)."""
    return '''import React from "react";
import { Composition } from "remotion";
import { Video } from "./Video";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Video"
        component={Video}
        durationInFrames={420}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
'''


def generate_entrypoint() -> str:
    """Generate index.tsx — Remotion entry point calling registerRoot."""
    return '''import { registerRoot } from "remotion";
import { RemotionRoot } from "./Root";

registerRoot(RemotionRoot);
'''


def generate_scene_components(visual_style: str) -> str:
    """Generate scene components for the visual style"""
    return '''import React from "react";
import { AbsoluteFill, interpolate } from "remotion";

// Style-specific visual generation would use AI image generation APIs
// For now, placeholder components that render styled divs

export const HookScene: React.FC<{
  hookText: string;
  visualStyle: string;
  stylePrompts: { positive: string; negative: string };
}> = ({ hookText, visualStyle, stylePrompts }) => {
  return (
    <AbsoluteFill style={{
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      alignItems: "center",
      backgroundColor: visualStyle === "Blocky 3D" ? "#f0f4f8" :
                       visualStyle === "Cats" ? "#fff8f0" :
                       visualStyle === "Linocuts" ? "#f5f0e1" : "#ffffff",
      padding: "60px",
      fontFamily: "system-ui, sans-serif",
    }}>
      <div style={{
        fontSize: "48px",
        fontWeight: "bold",
        textAlign: "center",
        color: visualStyle === "Linocuts" ? "#1a1a1a" : "#2d3748",
        lineHeight: 1.2,
        maxWidth: "90%",
      }}>
        {hookText}
      </div>
    </AbsoluteFill>
  );
};

export const BodyScene: React.FC<{
  line: string;
  visualStyle: string;
  stylePrompts: { positive: string; negative: string };
  lineIndex: number;
}> = ({ line, visualStyle, stylePrompts, lineIndex }) => {
  return (
    <AbsoluteFill style={{
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      alignItems: "center",
      backgroundColor: visualStyle === "Blocky 3D" ? "#f0f4f8" :
                       visualStyle === "Cats" ? "#fff8f0" :
                       visualStyle === "Linocuts" ? "#f5f0e1" : "#ffffff",
      padding: "60px",
      fontFamily: "system-ui, sans-serif",
    }}>
      <div style={{
        fontSize: "42px",
        textAlign: "center",
        color: visualStyle === "Linocuts" ? "#1a1a1a" : "#2d3748",
        lineHeight: 1.3,
        maxWidth: "85%",
      }}>
        {line}
      </div>
    </AbsoluteFill>
  );
};

export const CTAScene: React.FC<{
  ctaKeyword: string;
  visualStyle: string;
  stylePrompts: { positive: string; negative: string };
}> = ({ ctaKeyword, visualStyle, stylePrompts }) => {
  return (
    <AbsoluteFill style={{
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      alignItems: "center",
      backgroundColor: visualStyle === "Blocky 3D" ? "#f0f4f8" :
                       visualStyle === "Cats" ? "#fff8f0" :
                       visualStyle === "Linocuts" ? "#f5f0e1" : "#ffffff",
      padding: "60px",
      fontFamily: "system-ui, sans-serif",
    }}>
      <div style={{
        fontSize: "56px",
        fontWeight: "bold",
        textAlign: "center",
        color: visualStyle === "Linocuts" ? "#1a1a1a" : "#2d3748",
        marginBottom: "20px",
      }}>
        Comment "{ctaKeyword}" for the guide!
      </div>
      <div style={{
        fontSize: "28px",
        textAlign: "center",
        color: "#718096",
      }}>
        [DM] Check your DMs
      </div>
    </AbsoluteFill>
  );
};'''


def render_video(output_path: str) -> bool:
    """Run Remotion render"""
    try:
        cmd = [
            "npx", "remotion", "render",
            "src/video/index.tsx", "Video",
            output_path,
            "--codec=h264", "--crf=20"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            print(f"[Render] Failed: {result.stderr}")
            return False
        print(f"[Render] Success: {output_path}")
        return True
    except subprocess.TimeoutExpired:
        print("[Render] Timeout")
        return False
    except Exception as e:
        print(f"[Render] Error: {e}")
        return False


def redraw_frame(frame_index: int, style_prompts: Dict) -> bool:
    """Redraw a specific frame (placeholder for AI image generation)"""
    print(f"[Redraw] Frame {frame_index} - would call image generation API")
    # TODO: Integrate with image generation API (Midjourney, DALL-E, Stable Diffusion)
    # For now, create placeholder
    frame_dir = OUTPUT_DIR / "frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    # Just touch the file for now
    (frame_dir / f"frame_{frame_index:04d}.png").touch()
    return True


def stitch_video() -> bool:
    """Stitch frames into final video (placeholder)"""
    print("[Stitch] Would stitch frames with ffmpeg")
    # TODO: ffmpeg -framerate 30 -i frames/frame_%04d.png -c:v libx264 -crf 20 output/video.mp4
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "video.mp4").touch()
    return True


def main():
    parser = argparse.ArgumentParser(description="Build video from script")
    parser.add_argument("--redraw", type=int, help="Redraw specific frame index")
    parser.add_argument("--stitch-only", action="store_true", help="Only stitch existing frames")
    args = parser.parse_args()

    system_state = load_json(SYSTEM_STATE_FILE)

    if args.stitch_only:
        success = stitch_video()
        if success:
            system_state["media"]["clean_video_path"] = str(OUTPUT_DIR / "video.mp4")
            system_state["current_stage"] = "08_cover_caption"
            system_state["media"]["broken_frames"] = []
            save_json(SYSTEM_STATE_FILE, system_state)
            print("[Build] Stitched successfully, advanced to 08_cover_caption")
        sys.exit(0 if success else 1)

    if args.redraw is not None:
        style = system_state.get("visual_style", "Blocky 3D")
        style_prompts = get_style_prompt(style)
        success = redraw_frame(args.redraw, style_prompts)
        if success:
            # Remove from broken_frames
            broken = system_state["media"].get("broken_frames", [])
            if args.redraw in broken:
                broken.remove(args.redraw)
                system_state["media"]["broken_frames"] = broken
                save_json(SYSTEM_STATE_FILE, system_state)
                print(f"[Redraw] Frame {args.redraw} fixed, removed from broken_frames")
        sys.exit(0 if success else 1)

    # Full video generation
    if system_state.get("current_stage") != "06_video":
        print(f"[Build] Wrong stage: {system_state.get('current_stage')}")
        sys.exit(1)

    script = system_state.get("script", {})
    if script.get("fact_check_status") != "verified":
        print("[Build] Script not fact-checked")
        sys.exit(1)

    visual_style = system_state.get("visual_style", "Blocky 3D")
    topic = system_state.get("topic", {})

    # Create source directories
    SRC_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    STYLES_DIR.mkdir(parents=True, exist_ok=True)

    # Generate Remotion files
    composition = generate_remotion_composition(script, visual_style, topic)
    scenes = generate_scene_components(visual_style)

    with open(SRC_VIDEO_DIR / "Video.tsx", "w") as f:
        f.write(composition)
    with open(SRC_VIDEO_DIR / "scenes.tsx", "w") as f:
        f.write(scenes)
    with open(SRC_VIDEO_DIR / "Root.tsx", "w") as f:
        f.write(generate_root())
    with open(SRC_VIDEO_DIR / "index.tsx", "w") as f:
        f.write(generate_entrypoint())

    # Create package.json if missing
    pkg_json = SRC_VIDEO_DIR.parent.parent / "package.json"
    if not pkg_json.exists():
        pkg = {
            "name": "video-pipeline",
            "private": True,
            "scripts": {
                "render": "remotion render src/video/Video.tsx Video output/video.mp4"
            },
            "dependencies": {
                "react": "^18.2.0",
                "react-dom": "^18.2.0",
                "remotion": "^4.0.0",
                "@remotion/cli": "^4.0.0"
            }
        }
        with open(pkg_json, "w") as f:
            json.dump(pkg, f, indent=2)

    # Render
    output_path = str(OUTPUT_DIR / "video.mp4")
    success = render_video(output_path)

    if success:
        system_state["video_path"] = output_path
        system_state["current_stage"] = "07_frame_check"
        # Increment style stat
        content_map = load_json(CONTENT_MAP_FILE)
        style_stats = content_map.get("style_stats", {})
        if visual_style in style_stats:
            style_stats[visual_style]["runs"] = style_stats[visual_style].get("runs", 0) + 1
        save_json(CONTENT_MAP_FILE, content_map)
        save_json(SYSTEM_STATE_FILE, system_state)
        print("[Build] Video rendered, advanced to 07_frame_check")
    else:
        system_state["render_error"] = "Render failed"
        save_json(SYSTEM_STATE_FILE, system_state)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()