import { Composition, CalculateMetadataFunction } from "remotion";
import { Short, ShortProps } from "./Short";
import { ShortV2, V2Props } from "./V2";
import { ShortV3, V3Props } from "./V3";

const calc: CalculateMetadataFunction<ShortProps> = ({ props }) => ({
  durationInFrames: Math.max(30, Math.round(props.duration * 30)),
});
const calc2: CalculateMetadataFunction<V2Props> = ({ props }) => ({
  durationInFrames: Math.max(30, Math.round(props.duration * 30)),
});

const calc3: CalculateMetadataFunction<V3Props> = ({ props }) => ({
  durationInFrames: Math.max(30, Math.round(props.duration * 30)),
});

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Short"
      component={Short}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={600}
      calculateMetadata={calc}
      defaultProps={{ audio: "", duration: 20, accent: "#ffd60a", keywords: [], scenes: [], words: [], outro: { top: "УСЕ ПРО", acc: "СВІТ", bg: "#111", bg2: "#222", start: 18 } } as ShortProps}
    />
    <Composition
      id="ShortV2"
      component={ShortV2}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={600}
      calculateMetadata={calc2}
      defaultProps={{ audio: "", duration: 20, look: "punch", accent: "#ffd60a", keywords: [], words: [], scenes: [], outro: { start: 18, top: "УСЕ ПРО", acc: "СВІТ" } } as V2Props}
    />
    <Composition
      id="ShortV3"
      component={ShortV3}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={600}
      calculateMetadata={calc3}
      defaultProps={{ audio: "", duration: 20, theme: "svit", keywords: [], words: [], scenes: [], outro: { start: 18, top: "Тут усе про", acc: "світ" } } as V3Props}
    />
  </>
);
