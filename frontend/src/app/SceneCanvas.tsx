'use client';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Line, Html } from '@react-three/drei';
type Point=[number,number,number];type Box={id:string;min:Point;max:Point};
type Scene={id:string;bounds:{min:Point;max:Point};start:Point;goal:Point;obstacles:Box[]};
type Route={id:string;waypoints:Point[]};
const colors=['#315f89','#598778','#ad8150'];
function xyz(p:Point):[number,number,number]{return [p[0],p[2],p[1]]}
export default function SceneCanvas({scene,routes,selected,onSelect}:{scene:Scene|null;routes:Route[];selected:string|null;onSelect:(id:string)=>void}){
  if(!scene)return <div className="empty">Choose a scene to load its geometry.</div>;
  const [lo,hi]=[scene.bounds.min,scene.bounds.max];
  return <Canvas camera={{position:[14,13,15],fov:42}}><ambientLight intensity={1.25}/><directionalLight position={[8,12,8]} intensity={1}/><gridHelper args={[Math.max(...hi.map((v,i)=>v-lo[i])),10,'#9eabb7','#e0e6eb']}/><axesHelper args={[2]}/><mesh position={[(lo[0]+hi[0])/2,(lo[2]+hi[2])/2,(lo[1]+hi[1])/2]}><boxGeometry args={[hi[0]-lo[0],hi[2]-lo[2],hi[1]-lo[1]]}/><meshBasicMaterial color="#90a0ae" wireframe/></mesh>{scene.obstacles.map(o=><mesh key={o.id} position={[(o.min[0]+o.max[0])/2,(o.min[2]+o.max[2])/2,(o.min[1]+o.max[1])/2]}><boxGeometry args={[o.max[0]-o.min[0],o.max[2]-o.min[2],o.max[1]-o.min[1]]}/><meshStandardMaterial color="#bb756d" transparent opacity={.43}/><Html distanceFactor={16}><span className="obstacle-label">{o.id}</span></Html></mesh>)}<mesh position={xyz(scene.start)}><sphereGeometry args={[.18,18,18]}/><meshStandardMaterial color="#2875bc"/><Html><span className="point-label">START</span></Html></mesh><mesh position={xyz(scene.goal)}><sphereGeometry args={[.18,18,18]}/><meshStandardMaterial color="#32816a"/><Html><span className="point-label">GOAL</span></Html></mesh>{routes.map((r,i)=><group key={r.id} onClick={e=>{e.stopPropagation();onSelect(r.id)}}><Line points={r.waypoints.map(xyz)} color={r.id===selected?'#173f65':colors[i%colors.length]} lineWidth={r.id===selected?4:2.4}/>{r.waypoints.map((p,j)=><mesh key={j} position={xyz(p)}><sphereGeometry args={[.07,12,12]}/><meshStandardMaterial color={r.id===selected?'#173f65':colors[i%colors.length]}/></mesh>)}</group>)}<OrbitControls makeDefault/></Canvas>
}
