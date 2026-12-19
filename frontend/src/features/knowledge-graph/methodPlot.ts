import type { GraphNode } from "./graph.types";

type Branch = { node: GraphNode; relation: string };
type Position = { node: GraphNode; x: number; y: number; w: number; h: number; root: boolean; label: string; abbr: string };
type Wire = { id: string; d: string; tx: number; ty: number; relation: string };

// 原稿 plot 的节点尺寸、分列、折线和移动端排列。
export function plot(root: GraphNode, edges: Branch[], width: number, height: number, big: boolean, zoom: number) {
  const buttons: Position[] = [];
  const wires: Wire[] = [];
  function drawButton(n: GraphNode, x: number, y: number, w: number, h: number, root=false) {
 let label=n.label,abbr='';
 const tail=label.match(/^(.+)（([A-Z]+)）$/),lead=label.match(/^(TEACCH|SCERTS|JASPER|DIR\/Floortime|AAC) (.+)$/);
 if(tail){label=tail[1];abbr=tail[2]}
 if(lead){abbr=lead[1];label=lead[2]}
    buttons.push({ node: n, x, y, w, h, root, label, abbr });
  }
  function wire(id: string, d: string, tx: number, ty: number, relation: string) {
    wires.push({ id, d, tx, ty: ty - 16, relation });
  }
  const w = Math.min(width, 1280), count = edges.length;
 const mobile=w<752,compact=w<880,per=Math.ceil(count/2),one=count===1;
 const step=compact?104:112;
 const H=mobile?128+count*96:Math.max(per*step+32,count<3?248:304);
 const scale=zoom*(big&&!mobile?Math.max(1,Math.min(1.5,width/w,(height-8)/H)):1);
 if(mobile){
  const extent=Math.min(544,w-32),start=(w-extent)/2,branch=start+8,leaf=branch+(edges.some(e=>e.relation.length>4)?104:88);
  drawButton(root,start,56,extent,72,true);
  edges.forEach(({node,relation},i)=>{
   const y=152+i*96;
   drawButton(node,leaf,y,start+extent-leaf,72);
   wire(node.id,'M'+branch+' 96 V'+y+' H'+leaf,(branch+leaf)/2,y,relation);
  });
 }else{
  const mid=w/2,cy=H/2,margin=w>=936?32:16;
  const box=one?Math.min(264,Math.floor(w*.3/8)*8):w>=1040?248:w>=936?224:w>=880?216:w>=808?200:176;
  const cw=w>=936?200:w>=880?184:168;
  const centerX=one?Math.round(w*.3):mid;
  drawButton(root,centerX-cw/2,cy,cw,compact?112:128,true);
  const sides=[edges.slice(0,one?0:per),edges.slice(one?0:per)];
  sides.forEach((set,index)=>{
   const dir=index===0?-1:1;
   set.forEach(({node,relation},i)=>{
    const lane=i-(set.length-1)/2,y=cy+lane*step;
    const edgeX=one?Math.round(w*.72)-box/2:dir<0?margin:w-margin-box;
    drawButton(node,edgeX,y,box,compact?72:80);
    const start=centerX+dir*(cw/2+4),sy=cy+lane*24,end=dir<0?edgeX+box:edgeX;
    const gap=Math.abs(end-start),depth=Math.min(i,set.length-1-i);
    const inset=Math.max(8,Math.min((gap>=136?32:16)+depth*16,gap-(relation.length*14+32)));
    const turn=sy===y?start:start+dir*inset;
    const d='M'+start+' '+sy+(sy===y?'':' H'+turn+' V'+y)+' H'+end;
    wire(node.id,d,(turn+end)/2,y,relation);
   });
  });
 }
  return { w, H, mobile, compact, scale, buttons, wires };
}
