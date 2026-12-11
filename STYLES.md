# STYLES.md — Visual Style Templates for Fact-Style & Video Agents

## Style Selection Logic
- `fact-style-agent` picks style based on `content_map.json -> style_stats` (highest avg_score for topic pillar)
- Fallback priority: Blocky 3D > Cats > Linocuts > Stick Figures
- Style persists through video generation and frame check

---

## 1. Blocky 3D (Primary Default)

**Vibe**: Clean, modern, isometric 3D — like a polished mobile game or Notion illustration
**Best for**: Tech, productivity, finance, systems, frameworks

### Positive Prompt Template
```
isometric 3D illustration, low-poly blocky style, clean geometry, soft studio lighting,
pastel color palette (mint, coral, lavender, sky blue), smooth rounded edges,
subtle ambient occlusion, centered composition, minimal background,
high quality render, octane render style, 4k
```

### Negative Constraints (Anatomy & Artifacts)
```
NO: realistic human anatomy, photorealism, 5-fingered hands, detailed faces,
NO: messy lines, sketch style, watercolor, oil painting, gritty textures,
NO: extra limbs, 6 fingers, fused fingers, deformed hands, mutated anatomy,
NO: watermarks, text, logos, UI elements, borders, frames,
NO: dark shadows, harsh contrast, neon colors, cluttered composition
```

### Frame Composition Rules
- Characters: Simplified blocky figures, MITTEN HANDS ONLY (no separate fingers)
- Faces: Minimal — two dots for eyes, optional line for mouth
- Objects: Geometric primitives (cubes, cylinders, spheres) with beveled edges
- Text zones: Keep lower third clear for captions
- Camera: Fixed isometric angle (45° rotation, 35° elevation)

### Animation Cues (for Video Agent)
- Entrance: Scale 0→1 with elastic ease (300ms)
- Transitions: Smooth position lerp, subtle rotation on state change
- Emphasis: Brief scale pulse (1.1x, 150ms) on key points
- Exit: Scale 1→0 with fade (200ms)

---

## 2. Cats (High Engagement)

**Vibe**: Wholesome cat illustrations doing human things — expressive, relatable, meme-adjacent
**Best for**: Lifestyle, habits, psychology, relatable struggles, soft skills

### Positive Prompt Template
```
cute cartoon cat illustration, chibi style, big expressive eyes, round shapes,
warm color palette (cream, peach, sage, terracotta), soft cel shading,
whiskers, triangle ears, paw pads visible, playful personality,
clean vector art, flat design with subtle gradients, 4k
```

### Negative Constraints (Anatomy & Artifacts)
```
NO: realistic cats, photorealistic fur, human hands on cats, 5-fingered paws,
NO: extra legs, 6 toes, fused toes, deformed paws, mutated anatomy,
NO: scary, aggressive, or unsettling expressions, sharp teeth, claws extended,
NO: messy sketch lines, watercolor bleed, paper texture, watermarks,
NO: text, logos, UI elements, borders, dark themes, high contrast
```

### Frame Composition Rules
- Cats: Always 4 legs, 4 toes per paw (drawn as 3 visible + 1 implied), mitten paws preferred
- Faces: Large eyes (1/3 face height), tiny nose, expressive mouth shapes
- Poses: Human-like (sitting at desk, holding phone, thinking, celebrating)
- Props: Scaled to cat size (tiny laptop, giant coffee mug)
- Text zones: Keep lower third + right side clear for captions

### Animation Cues
- Entrance: Bounce in with overshoot (400ms)
- Tail: Subtle sway loop (2s period)
- Ears: Rotate toward action/focus
- Emphasis: Whole-body squash/stretch on key beats
- Exit: Hop off screen with rotation

---

## 3. Linocuts (Artistic/Authority)

**Vibe**: Bold linocut/woodcut print style — high contrast, textured, authoritative yet artistic
**Best for**: Philosophy, deep concepts, history, science, "timeless wisdom" topics

### Positive Prompt Template
```
linocut print style, woodcut illustration, bold black lines on cream paper,
carved texture, high contrast, expressive mark-making, limited palette (black, cream, one accent: burnt orange or deep teal),
strong silhouettes, dramatic chiaroscuro, vintage print aesthetic,
artisanal imperfections, 4k scan quality
```

### Negative Constraints (Anatomy & Artifacts)
```
NO: realistic anatomy, smooth gradients, photorealism, soft shading,
NO: 5-fingered hands, detailed fingernails, anatomical precision,
NO: extra fingers, 6 fingers, fused digits, mutated hands,
NO: modern digital clean lines, vector perfection, anti-aliased edges,
NO: bright neon colors, full color photos, watermarks, text, borders
```

### Frame Composition Rules
- Figures: Silhouette-first, bold graphic shapes
- Hands: SIMPLIFIED MITTENS or abstract gesture shapes — NO individual fingers
- Faces: Minimal carving — eye sockets as negative space, suggestion of features
- Texture: Visible gouge marks, ink texture, paper grain
- Text zones: Lower third clear, high contrast for caption legibility

### Animation Cues
- Entrance: "Ink wipe" reveal (progressive stroke draw, 500ms)
- Transitions: Cross-dissolve with texture overlay
- Emphasis: Brief accent color flash (burnt orange/teal)
- Exit: Reverse ink wipe or fade to paper texture

---

## 4. Stick Figures (Clarity/Speed)

**Vibe**: Ultra-simple stick figures — maximum clarity, minimum distraction, xkcd/Randall Munroe energy
**Best for**: Quick tutorials, logic flows, decision trees, "here's the mental model" content

### Positive Prompt Template
```
minimalist stick figure illustration, clean white background, thick black lines (3-4px),
circle heads, line bodies, simple jointed limbs, xkcd style,
single accent color (blue or red) for highlights only,
maximum readability at small sizes, vector crisp, 4k
```

### Negative Constraints (Anatomy & Artifacts)
```
NO: realistic proportions, curved organic lines, detailed anatomy,
NO: hands with fingers (use line-end dots or tiny circles MAX),
NO: 5 fingers, 6 fingers, fused fingers, any hand detail,
NO: facial features beyond optional eye dots, hair, clothing details,
NO: shading, gradients, textures, watermarks, borders, frames,
NO: complex backgrounds, perspective depth, 3D effects
```

### Frame Composition Rules
- Figures: Circle head (12px), line torso, 2-line arms, 2-line legs
- Hands: Single dot at wrist line end OR tiny 3px circle — NEVER fingers
- Feet: Line ends or tiny perpendicular ticks
- Poses: Expressive through limb angles only (slumped, reaching, jumping)
- Text zones: Ample whitespace around figures, captions never overlap

### Animation Cues
- Entrance: Draw-on stroke animation (300ms per figure)
- Transitions: Morph between poses (line endpoints lerp)
- Emphasis: Accent color flash on key figure part
- Exit: Erase animation (reverse draw-on)

---

## Universal Technical Specs (All Styles)

### Output Requirements
- Resolution: 1080x1920 (9:16 vertical)
- Format: PNG sequence for frames, MP4 for final video
- Frame rate: 30 fps
- Caption safe zone: Bottom 280px (lower 14.5%)

### Caption Zone Rules (STRICT)
- NO visual elements in bottom 280px
- NO hands, faces, text, or key action in caption zone
- Frame-check-agent WILL flag and redraw violations

### Style Consistency Checklist (Frame Check Agent Uses This)
- [ ] Correct style markers present (Blocky: isometric/rounded; Cats: whiskers/ears; Linocut: gouge marks; Sticks: line weight)
- [ ] NO anatomy violations per style's negative constraints
- [ ] Caption zone clear
- [ ] Consistent line weight / render quality across frames
- [ ] Color palette matches style spec

### Style Performance Tracking (Updated by Lesson Agent)
```json
// In content_map.json -> style_stats
"Blocky 3D": { "runs": 0, "avg_score": 0.0, "best_hook_type": null },
"Cats": { "runs": 0, "avg_score": 0.0, "best_hook_type": null },
"Linocuts": { "runs": 0, "avg_score": 0.0, "best_hook_type": null },
"Stick Figures": { "runs": 0, "avg_score": 0.0, "best_hook_type": null }
```