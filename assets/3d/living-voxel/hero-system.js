// ASHVEIL Living Voxel hero system — first isolated prototype.
// Each cube has persistent per-particle state. InstancedMesh keeps the mobile draw-call
// budget low without merging the particles into one rigid surface.
const PRESETS = {
  fighter: {
    height: 3.528, count: 500, cube: 0.090, width: 1.078, depth: 0.638,
    mobility: 0.31, palette: [0x11151a,0x1d232a,0x303840,0x48515a,0x687078]
  },
  archer: {
    height: 3.108, count: 675, cube: 0.075, width: 0.858, depth: 0.539,
    mobility: 0.49, palette: [0x344c31,0x536b3b,0x78824b,0x765238,0x9b8052,0xb0a06a]
  },
  mage: {
    height: 2.751, count: 1030, cube: 0.05875, width: 0.748, depth: 0.506,
    mobility: 0.84, palette: [0x28275f,0x41449a,0x4f67c6,0x368eae,0x58c4d2,0x8056c7,0xa18add]
  }
};

function seeded(seed) {
  let x = seed >>> 0;
  return function() {
    x += 0x6D2B79F5;
    let t = x;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sampleEllipsoid(random, center, radii) {
  // Rejection sampling produces a soft volumetric cloud, not a surface shell.
  let x=0,y=0,z=0;
  do {
    x=random()*2-1; y=random()*2-1; z=random()*2-1;
  } while (x*x+y*y+z*z>1);
  const radial=0.68+random()*0.43;
  return [
    center[0]+x*radii[0]*radial,
    center[1]+y*radii[1]*radial,
    center[2]+z*radii[2]*radial
  ];
}

function buildRegions(h,w,d) {
  // Overlapping volumes deliberately soften anatomy and avoid crisp block-man silhouettes.
  // Adult reference proportions: head ~= 1/8 H; pelvis/crotch near 1/2 H;
  // thigh and lower leg each occupy roughly one quarter of total height.
  // Shorten the torso volume instead of stretching the legs or changing total height.
  return [
    {c:[0,h*.925,0],r:[w*.19,h*.072,d*.25],weight:0.10,part:"head"},
    {c:[0,h*.705,0],r:[w*.33,h*.125,d*.31],weight:0.21,part:"core"},
    {c:[0,h*.565,0],r:[w*.265,h*.085,d*.27],weight:0.10,part:"core"},
    {c:[0,h*.49,0],r:[w*.255,h*.075,d*.25],weight:0.07,part:"core"},
    {c:[-w*.285,h*.69,0],r:[w*.145,h*.16,d*.19],weight:0.09,part:"leftArm"},
    {c:[w*.285,h*.69,0],r:[w*.145,h*.16,d*.19],weight:0.09,part:"rightArm"},
    // Long thigh-to-ankle envelopes; the pelvis overlaps only the upper ends.
    {c:[-w*.195,h*.255,0],r:[w*.112,h*.245,d*.19],weight:0.12,part:"leftLeg"},
    {c:[w*.195,h*.255,0],r:[w*.112,h*.245,d*.19],weight:0.12,part:"rightLeg"},
    {c:[0,h*.62,0],r:[w*.46,h*.26,d*.44],weight:0.10,part:"halo"}
  ];
}

export function createLivingVoxelHero(THREE, classKey="fighter") {
  const preset=PRESETS[classKey]||PRESETS.fighter;
  const h=preset.height,w=preset.width,d=preset.depth;
  const random=seeded(classKey==="fighter"?1701:classKey==="archer"?2903:4109);
  const regions=buildRegions(h,w,d);
  const weights=regions.reduce((sum,r)=>sum+r.weight,0);
  const geometry=new THREE.BoxGeometry(preset.cube,preset.cube,preset.cube);
  const material=new THREE.MeshStandardMaterial({
    color:0xffffff, roughness:.72, metalness:.08, vertexColors:false
  });
  const mesh=new THREE.InstancedMesh(geometry,material,preset.count);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.frustumCulled=false;
  mesh.castShadow=false;
  mesh.receiveShadow=false;
  mesh.name="LivingVoxelParticles_"+classKey;
  const dummy=new THREE.Object3D();
  const base=new Float32Array(preset.count*3);
  const phases=new Float32Array(preset.count);
  const scales=new Float32Array(preset.count);
  const palette=preset.palette;
  const paletteColors=palette.map(c=>new THREE.Color(c));
  const color=new THREE.Color();
  const regionFor=[];
  for(let i=0;i<preset.count;i++){
    let pick=random()*weights,region=regions[0];
    for(const candidate of regions){pick-=candidate.weight;if(pick<=0){region=candidate;break}}
    const p=sampleEllipsoid(random,region.c,region.r);
    // A few detached flecks make the contour breathe instead of ending at a hard edge.
    const looseness=region.part==="halo"?1.24:1;
    p[0]+=(random()-.5)*preset.cube*1.3*looseness;
    p[1]+=(random()-.5)*preset.cube*1.3*looseness;
    p[2]+=(random()-.5)*preset.cube*1.3*looseness;
    base[i*3]=p[0];base[i*3+1]=p[1];base[i*3+2]=p[2];
    phases[i]=random()*Math.PI*2;
    scales[i]=.58+random()*.72;
    regionFor[i]=region.part;
    const c1=paletteColors[Math.floor(random()*paletteColors.length)];
    color.copy(c1).multiplyScalar(.82+random()*.34);
    mesh.setColorAt(i,color);
    dummy.position.set(p[0],p[1],p[2]);
    dummy.rotation.set(random()*.4,random()*.4,random()*.4);
    const s=preset.cube*scales[i];
    dummy.scale.set(s/preset.cube,s/preset.cube,s/preset.cube);
    dummy.updateMatrix();
    mesh.setMatrixAt(i,dummy.matrix);
  }
  // Normalize the generated cloud vertically so the class preset height is measurable
  // and its lowest cube rests on y=0 rather than floating above the arena.
  let minY=Infinity,maxY=-Infinity;
  for(let i=0;i<preset.count;i++){const y=base[i*3+1];minY=Math.min(minY,y);maxY=Math.max(maxY,y)}
  const yScale=(h-preset.cube)/(Math.max(.001,maxY-minY));
  for(let i=0;i<preset.count;i++){
    const ix=i*3;
    base[ix+1]=(base[ix+1]-minY)*yScale+preset.cube*scales[i]*.5;
    dummy.position.set(base[ix],base[ix+1],base[ix+2]);
    const s=preset.cube*scales[i];
    dummy.scale.set(s/preset.cube,s/preset.cube,s/preset.cube);
    dummy.updateMatrix();
    mesh.setMatrixAt(i,dummy.matrix);
  }
  mesh.instanceMatrix.needsUpdate=true;
  if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true;

  const group=new THREE.Group();
  group.name="ASHVEIL_LivingVoxel_"+classKey;
  group.add(mesh);
  group.userData.classKey=classKey;
  group.userData.targetHeight=h;
  group.userData.particleCount=preset.count;
  group.userData.particleDensity=classKey==="fighter"?"low":classKey==="mage"?"very-high":"medium";
  group.userData.mobility=preset.mobility;
  group.userData.voxelSockets={
    leftShoulder:new THREE.Vector3(-w*.27,h*.78,0),
    rightShoulder:new THREE.Vector3(w*.27,h*.78,0),
    leftForearm:new THREE.Vector3(-w*.31,h*.56,0),
    rightForearm:new THREE.Vector3(w*.31,h*.56,0),
    back:new THREE.Vector3(0,h*.66,d*.38)
  };
  // Anatomical landmarks are shared across classes and scaled from each class preset.
  // They are control pivots, not hard mesh boundaries: particles remain a soft, overlapping cloud.
  const skeleton={
    leftShoulder:new THREE.Vector3(-w*.255,h*.78,0), rightShoulder:new THREE.Vector3(w*.255,h*.78,0),
    leftElbow:new THREE.Vector3(-w*.355,h*.665,0), rightElbow:new THREE.Vector3(w*.355,h*.665,0),
    leftWrist:new THREE.Vector3(-w*.415,h*.545,0), rightWrist:new THREE.Vector3(w*.415,h*.545,0),
    leftHip:new THREE.Vector3(-w*.185,h*.49,0), rightHip:new THREE.Vector3(w*.185,h*.49,0),
    leftKnee:new THREE.Vector3(-w*.205,h*.255,0), rightKnee:new THREE.Vector3(w*.205,h*.255,0),
    leftAnkle:new THREE.Vector3(-w*.215,h*.055,0), rightAnkle:new THREE.Vector3(w*.215,h*.055,0)
  };
  group.userData.skeleton=skeleton;
  group.userData.jointMap={shoulders:["leftShoulder","rightShoulder"],elbows:["leftElbow","rightElbow"],wrists:["leftWrist","rightWrist"],hips:["leftHip","rightHip"],knees:["leftKnee","rightKnee"],ankles:["leftAnkle","rightAnkle"]};
  group.userData.modules=[];
  group.userData.attachVoxelModule=function(module,socket="back"){
    const anchor=group.userData.voxelSockets[socket]||group.userData.voxelSockets.back;
    module.position.copy(anchor);
    group.add(module);
    group.userData.modules.push({module,socket});
    return module;
  };

  let action="",actionTime=0,actionDuration=.55,actionStrength=0,gaitPhase=0;
  group.userData.setAction=function(name,strength=1,duration=.55){
    action=name;actionTime=duration;actionDuration=duration;actionStrength=strength;
  };
  group.userData.getAction=()=>actionTime>0?action:"";
  group.userData.update=function(dt,time,locomotion=0,turning=0){
    actionTime=Math.max(0,actionTime-dt);
    const actionFade=actionTime>0?Math.sin(Math.PI*(1-actionTime/actionDuration)):0;
    const activeAction=actionTime>0?action:"";
    const stride=THREE.MathUtils.clamp(locomotion,0,1);
    const turnBlend=THREE.MathUtils.clamp(turning,0,1);
    const mobility=preset.mobility;
    const runBlend=THREE.MathUtils.clamp((stride-.72)/.28,0,1);
    const walkBlend=THREE.MathUtils.clamp((stride-.035)/.48,0,1)*(1-runBlend*.18);
    const idle=Math.max(0,1-walkBlend);
    const gaitFrequency=1.25+runBlend*.70;
    gaitPhase+=Math.max(0,Math.min(dt,.05))*Math.PI*2*gaitFrequency*walkBlend;
    const cycle=((gaitPhase/(Math.PI*2))%1+1)%1;
    const sampleCurve=(keys,p)=>{for(let k=1;k<keys.length;k++){if(p<=keys[k][0]){const a=keys[k-1],b=keys[k],t=THREE.MathUtils.clamp((p-a[0])/(b[0]-a[0]),0,1),e=t*t*(3-2*t);return a[1]+(b[1]-a[1])*e}}return keys[keys.length-1][1]};
    const legCurves=[
      [[0,25],[.08,20],[.30,5],[.50,-10],[.62,-10],[.75,10],[.87,25],[1,25]],
      [[0,5],[.08,15],[.30,5],[.50,8],[.62,35],[.75,60],[.87,25],[1,5]],
      [[0,0],[.08,-8],[.30,5],[.50,12],[.62,18],[.75,5],[.87,0],[1,0]]
    ];
    for(let i=0;i<preset.count;i++){
      const ix=i*3,bx=base[ix],by=base[ix+1],bz=base[ix+2],phase=phases[i];
      const normalizedY=by/h,part=regionFor[i];
      const wave=Math.sin(time*(2.1+mobility*3.2)+phase+normalizedY*5.2);
      const fine=Math.sin(time*(4.4+mobility*5.4)+phase*1.7);
      const gaitRate=gaitFrequency*2*Math.PI;
      const gait=Math.sin(gaitPhase);
      const gaitOpposite=-gait;
      const gaitAmp=walkBlend*(.72+runBlend*.28);
      const isLeg=part==="leftLeg"||part==="rightLeg";
      const isArm=part==="leftArm"||part==="rightArm";
      const isCore=part==="core"||part==="halo"||part==="head";
      // Keep leg particles calm: the gait drives the limb, while only a tiny local shimmer remains.
      const particleMotion=isLeg?.22:1;
      let x=bx+wave*mobility*.009*particleMotion+fine*mobility*.004*particleMotion;
      let y=by+wave*mobility*.007*particleMotion+fine*mobility*.003*particleMotion;
      let z=bz+Math.cos(time*(2.5+mobility*3)+phase)*mobility*.007*particleMotion;
      // Joint-driven limb articulation: particles are projected onto anatomical segments.
      const rotateZ=(px,py,pz,pivot,angle)=>{const dx=px-pivot.x,dy=py-pivot.y,c=Math.cos(angle),sn=Math.sin(angle);return [pivot.x+dx*c-dy*sn,pivot.y+dx*sn+dy*c,pz]};
      const rotateX=(px,py,pz,pivot,angle)=>{const dy=py-pivot.y,dz=pz-pivot.z,c=Math.cos(angle),sn=Math.sin(angle);return [px,pivot.y+dy*c-dz*sn,pivot.z+dy*sn+dz*c]};
      if(isArm){
        const left=part==="leftArm",prefix=left?"left":"right";
        const shoulder=skeleton[prefix+"Shoulder"],elbow=skeleton[prefix+"Elbow"],wrist=skeleton[prefix+"Wrist"];
        const vx=wrist.x-shoulder.x,vy=wrist.y-shoulder.y;
        const t=THREE.MathUtils.clamp(((bx-shoulder.x)*vx+(by-shoulder.y)*vy)/(vx*vx+vy*vy),0,1);
        const swing=(left?gaitOpposite:gait)*gaitAmp;
        const shoulderAngle=swing*.34+((activeAction==="attack"||activeAction==="heavyAttack")?-.22*actionFade:0)+((activeAction==="cast"||activeAction==="skill")?.18*actionFade:0);
        const elbowAngle=.10+swing*.12+((activeAction==="guard"||activeAction==="block")?-.48*actionFade:0)+((activeAction==="cast"||activeAction==="skill")?-.24*actionFade:0);
        let p=rotateZ(x,y,z,shoulder,shoulderAngle);
        if(t>.42){const elbowT=(t-.42)/.58;const pivot=rotateZ(elbow.x,elbow.y,0,shoulder,shoulderAngle);p=rotateZ(p[0],p[1],p[2],{x:pivot[0],y:pivot[1]},elbowAngle*elbowT)}
        x=p[0];y=p[1];z=p[2];
      }else if(isLeg){
        const left=part==="leftLeg",prefix=left?"left":"right";
        const hip=skeleton[prefix+"Hip"],knee=skeleton[prefix+"Knee"];
        const t=THREE.MathUtils.clamp((hip.y-by)/Math.max(.001,hip.y-skeleton[prefix+"Ankle"].y),0,1);
        const sidePhase=(cycle+(left?0:.5))%1;
        const stance=sidePhase<.60;
        const swingProgress=stance?0:(sidePhase-.60)/.40;
        const swingEase=swingProgress*swingProgress*(3-2*swingProgress);
        const phaseHip=sampleCurve(legCurves[0],sidePhase);
        const phaseKnee=sampleCurve(legCurves[1],sidePhase);
        const phaseAnkle=sampleCurve(legCurves[2],sidePhase);
        const hipAngle=-phaseHip*Math.PI/180*gaitAmp+((activeAction==="dash"||activeAction==="dodge")?-.18*actionFade:0);
        const kneeAngle=phaseKnee*Math.PI/180*gaitAmp+((activeAction==="dash"||activeAction==="dodge")?.32*actionFade:0);
        const ankleAngle=phaseAnkle*Math.PI/180*gaitAmp;
        let p=rotateX(x,y,z,hip,hipAngle);
        const kneePivot=rotateX(knee.x,knee.y,0,hip,hipAngle);
        if(t>.40)p=rotateX(p[0],p[1],p[2],{x:kneePivot[0],y:kneePivot[1],z:kneePivot[2]},kneeAngle*THREE.MathUtils.clamp((t-.40)/.60,0,1));
        const ankle=skeleton[prefix+"Ankle"];
        const anklePivot=rotateX(ankle.x,ankle.y,0,hip,hipAngle);
        const lowerBlend=THREE.MathUtils.clamp((.19-normalizedY)/.14,0,1);
        if(lowerBlend>.01)p=rotateX(p[0],p[1],p[2],{x:anklePivot[0],y:anklePivot[1],z:anklePivot[2]},-ankleAngle*lowerBlend);
        x=p[0];y=p[1];z=p[2];
        // A 60/40 stance/swing cycle: the support foot rolls through the ground,
        // then the knee folds to clear the floor before extending for heel contact.
        const footTravel=stance?(0.5-sidePhase/.60):(-.5+swingEase);
        const footLift=stance?0:Math.sin(Math.PI*swingProgress)*.055*h*gaitAmp;
        const lowerLegWeight=THREE.MathUtils.clamp((.48-normalizedY)/.32,0,1);
        z+=footTravel*.115*h*gaitAmp*lowerLegWeight;
        y+=footLift*lowerLegWeight;
      }
      // Idle breathing and a soft, continuous particle drift.
      const breath=Math.sin(time*2.15+normalizedY*2.4)*.012*h*idle;
      if(isLeg&&turnBlend>.01&&walkBlend<.08){const side=part==="leftLeg"?-1:1;x-=side*turnBlend*.0025*h;z+=turnBlend*.003*h;}
      y+=breath*(normalizedY>.43?1:.35);
      z+=Math.sin(time*1.7+phase)*.008*h*idle;
      // Walk/run: alternating legs, counter-swinging arms and a subtle forward lean.
      // Keep torso/head/halo coherent: only limb regions receive alternating gait offsets.
      const leg=isLeg,arm=isArm;
      if(leg){
        const legSwing=part==="leftLeg"?gait:gaitOpposite;
        y+=Math.max(0,legSwing)*gaitAmp*.012*h;
        z+=legSwing*gaitAmp*.010*h;
        x+=legSwing*gaitAmp*.002*h*(part==="leftLeg"?-1:1);
      }else if(arm){
        const armSwing=part==="leftArm"?gaitOpposite:gait;
        z+=armSwing*gaitAmp*.032*h;
        x+=armSwing*gaitAmp*.008*h*(part==="leftArm"?-1:1);
      }
      if(isCore){
        const weightShift=Math.sin(gaitPhase)*gaitAmp*.015*h;
        x+=weightShift*(normalizedY<.48?.72:.22);
        y+=Math.sin(gaitPhase*2)*gaitAmp*.006*h;
        z-=runBlend*.012*h*(normalizedY>.35?.65:.15);
      }
      let actionLean=0,actionLift=0,actionTwist=0,actionSpread=0;
      if(activeAction==="cast"||activeAction==="channel"||activeAction==="skill"){
        actionLean=.025;actionLift=normalizedY>.45?actionFade*.055*h:0;
        if(arm&&part==="rightArm"){z-=actionFade*actionStrength*.28*h;y+=actionFade*actionStrength*.09*h;x+=actionFade*.035*h}
        if(part==="leftArm"){z-=actionFade*.12*h;y+=actionFade*.07*h}
      }else if(activeAction==="attack"||activeAction==="heavyAttack"){
        const power=activeAction==="heavyAttack"?1.35:1;
        actionLean=.045*power*actionFade;actionTwist=.09*power*actionFade;
        if(arm&&part==="rightArm"){z-=actionFade*actionStrength*.34*h*power;y+=actionFade*.035*h;x+=actionFade*.045*h*power}
        if(leg&&part==="rightLeg")z+=actionFade*.055*h;
      }else if(activeAction==="hit"||activeAction==="heavyHit"||activeAction==="magicHit"){
        const dx=bx,dy=by-h*.55,dz=bz,len=Math.hypot(dx,dy,dz)||1;
        const power=activeAction==="heavyHit"?1.45:activeAction==="magicHit"?.82:1;
        const push=actionFade*actionStrength*.13*h*power;
        x+=dx/len*push;y+=dy/len*push;z+=dz/len*push;
        actionLean=-.055*actionFade*power;actionTwist=.1*actionFade;
      }else if(activeAction==="dash"||activeAction==="dodge"){
        actionLean=.16*actionFade;actionSpread=.045*actionFade;
        z+=actionFade*actionStrength*.2*h;
        if(leg)y-=actionFade*.045*h;
      }else if(activeAction==="guard"||activeAction==="block"){
        actionLean=-.035*actionFade;
        if(arm){z-=actionFade*.12*h;y+=actionFade*.09*h}
        if(leg)y-=actionFade*.025*h;
      }else if(activeAction==="death"){
        actionLean=.22*actionFade;actionSpread=.11*actionFade;
        y-=actionFade*actionStrength*.24*h*(.45+normalizedY);
        z+=actionFade*.045*h;
      }else if(activeAction==="respawn"){
        actionLift=actionFade*.2*h;
        actionSpread=-.055*actionFade;
      }else if(activeAction==="victory"){
        actionLift=actionFade*.11*h;
        if(arm){y+=actionFade*.15*h;z-=actionFade*.1*h}
      }else if(activeAction==="interact"){
        if(part==="rightArm"){z-=actionFade*.18*h;y-=actionFade*.055*h}
        actionLean=.035*actionFade;
      }
      y+=actionLift;
      z-=actionLean*h*(normalizedY>.4?1:.25);
      x+=actionTwist*by/h*(bx<0?-1:1);
      const s=preset.cube*scales[i]*(1+wave*mobility*.035+actionSpread);
      dummy.position.set(x,y,z);
      dummy.rotation.set(
        wave*mobility*.10+(leg?gait*gaitAmp*.13:arm?(part==="leftArm"?gaitOpposite:gait)*gaitAmp*.09:0)+actionLean*.7,
        phase+time*mobility*.06+actionTwist,
        fine*mobility*.10+(leg?gait*gaitAmp*.12:arm?(part==="leftArm"?gaitOpposite:gait)*gaitAmp*.08:0)+actionTwist*(bx<0?-1:1)
      );
      dummy.scale.set(s/preset.cube,s/preset.cube,s/preset.cube);
      dummy.updateMatrix();
      mesh.setMatrixAt(i,dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate=true;
  };
  return group;
}

export const LIVING_VOXEL_PRESETS=PRESETS;
