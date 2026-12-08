import AreaMap from './AreaMap';
import type { MapProps } from './atlasData';
export type LiveMapProps = MapProps & {
  center: { latitude: number; longitude: number };
  radius: number;
  disabled: boolean;
  onSearchCenter: (center: { latitude: number; longitude: number }) => void;
};
export default function LiveMap(props: LiveMapProps) {
  return <AreaMap {...props} />;
}
