import React from "react";
import { AbsoluteFill, interpolate } from "@remotion/core";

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
};