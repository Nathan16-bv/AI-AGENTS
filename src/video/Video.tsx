import { Composition, Sequence } from "@remotion/core";
import { HookScene, BodyScene, CTAScene } from "./scenes";

export const Video: React.FC = () => (
  <Composition
    id="video"
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={420}
    defaultProps={}
  >
    
    // Hook Scene (0-3s)
    <Sequence from={0} durationInFrames={90} name="hook">
      <HookScene
        hookText="Stop setting goals. Do this instead."
        visualStyle="Cats"
        stylePrompts={"positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k", "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"}
      />
    </Sequence>
    // Body Line 1
    <Sequence from={90} durationInFrames={80} name="body-0">
      <BodyScene
        line="Goals create a binary pass/fail that kills momentum."
        visualStyle="Cats"
        stylePrompts={"positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k", "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"}
        lineIndex=0
      />
    </Sequence>
    // Body Line 2
    <Sequence from={170} durationInFrames={60} name="body-1">
      <BodyScene
        line="Systems create compounding daily progress."
        visualStyle="Cats"
        stylePrompts={"positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k", "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"}
        lineIndex=1
      />
    </Sequence>
    // Body Line 3
    <Sequence from={230} durationInFrames={100} name="body-2">
      <BodyScene
        line="James Clear proved this: 1% better daily = 37x yearly."
        visualStyle="Cats"
        stylePrompts={"positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k", "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"}
        lineIndex=2
      />
    </Sequence>
    // CTA Scene
    <Sequence from={330} durationInFrames={90} name="cta">
      <CTAScene
        ctaKeyword="system"
        visualStyle="Cats"
        stylePrompts={"positive": "cute cartoon cat illustration, chibi style, big expressive eyes, round shapes, warm color palette, soft cel shading, whiskers, triangle ears, paw pads visible, playful personality, clean vector art, flat design with subtle gradients, 4k", "negative": "realistic cats, photorealistic fur, human hands on cats, 5-fingered paws, extra legs, 6 toes, fused toes, deformed paws, mutated anatomy, scary, aggressive, or unsettling expressions, sharp teeth, claws extended, messy sketch lines, watercolor bleed, paper texture, watermarks, text, logos, UI elements, borders, dark themes, high contrast"}
      />
    </Sequence>
  </Composition>
);