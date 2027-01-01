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
    {c:[-w*.405,h*.69,0],r:[w*.15,h*.16,d*.19],weight:0.09,part:"rightArm"},
    {c:[w*.405,h*.69,0],r:[w*.15,h*.16,d*.19],weight:0.09,part:"leftArm"},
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
    leftShoulder:new THREE.Vector3(-w*.32,h*.78,0),
    rightShoulder:new THREE.Vector3(w*.32,h*.78,0),
    leftForearm:new THREE.Vector3(-w*.39,h*.56,0),
    rightForearm:new THREE.Vector3(w*.39,h*.56,0),
    back:new THREE.Vector3(0,h*.66,d*.38)
  };
  // Anatomical landmarks are shared across classes and scaled from each class preset.
  // They are control pivots, not hard mesh boundaries: particles remain a soft, overlapping cloud.
  const skeleton={
    leftShoulder:new THREE.Vector3(w*.34,h*.78,0), rightShoulder:new THREE.Vector3(-w*.34,h*.78,0),
    leftElbow:new THREE.Vector3(w*.47,h*.665,0), rightElbow:new THREE.Vector3(-w*.47,h*.665,0),
    leftWrist:new THREE.Vector3(w*.56,h*.545,0), rightWrist:new THREE.Vector3(-w*.56,h*.545,0),
    leftHip:new THREE.Vector3(-w*.185,h*.49,0), rightHip:new THREE.Vector3(w*.185,h*.49,0),
    leftKnee:new THREE.Vector3(-w*.205,h*.255,0), rightKnee:new THREE.Vector3(w*.205,h*.255,0),
    leftAnkle:new THREE.Vector3(-w*.215,h*.055,0), rightAnkle:new THREE.Vector3(w*.215,h*.055,0)
  };
  group.userData.skeleton=skeleton;
  group.userData.jointMap={shoulders:["leftShoulder","rightShoulder"],elbows:["leftElbow","rightElbow"],wrists:["leftWrist","rightWrist"],hips:["leftHip","rightHip"],knees:["leftKnee","rightKnee"],ankles:["leftAnkle","rightAnkle"]};
  // A temporary voxel weapon is assembled at the right wrist for Fighter's
  // Vortex of the Brand. Its cubes stay a separate InstancedMesh.
  const fanWeaponPivot=new THREE.Group();
  fanWeaponPivot.name="VortexBrandVoxelSword";
  fanWeaponPivot.position.copy(skeleton.rightWrist);
  const swordGeometry=new THREE.BoxGeometry(1,1,1);
  const swordMaterial=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.48,metalness:.38});
  const swordMesh=new THREE.InstancedMesh(swordGeometry,swordMaterial,17);
  swordMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  swordMesh.frustumCulled=false;
  const swordParts=[
    [0,-.17,0,.105,0x443b37],[0,-.07,0,.09,0x8c765f],
    [-.19,.075,0,.105,0xb6a184],[-.095,.075,0,.10,0xc7b394],[0,.075,0,.10,0xc7b394],[.095,.075,0,.10,0xb6a184],[.19,.075,0,.105,0x8c765f],
    [0,.19,0,.12,0xb7b0a1],[0,.32,0,.115,0xc8c3b5],[0,.45,0,.11,0xd4cfc0],
    [0,.58,0,.105,0xd8d4c7],[0,.71,0,.095,0xc8c3b5],[0,.82,0,.085,0xb7b0a1],
    [0,.92,0,.075,0xd8d4c7],[0,1.005,0,.065,0xe4ddca],
    [0,-.255,0,.09,0x665342],[0,.12,.045,.07,0x8b7b68]
  ];
  const swordDummy=new THREE.Object3D(),swordColor=new THREE.Color();
  for(let i=0;i<swordParts.length;i++){const p=swordParts[i],size=p[3];swordDummy.position.set(p[0],p[1],p[2]);swordDummy.scale.set(size,size,size);swordDummy.updateMatrix();swordMesh.setMatrixAt(i,swordDummy.matrix);swordColor.setHex(p[4]);swordMesh.setColorAt(i,swordColor)}
  swordMesh.instanceMatrix.needsUpdate=true;if(swordMesh.instanceColor)swordMesh.instanceColor.needsUpdate=true;
  fanWeaponPivot.add(swordMesh);group.add(fanWeaponPivot);fanWeaponPivot.visible=false;
  group.userData.fanWeaponPivot=fanWeaponPivot;

  // Permanent class-specific basic-attack props: Mage holds a charged voxel orb;
  // Archer carries a voxel spear. They are assembled once and animated in place.
  const basicPropPivot=new THREE.Group();
  basicPropPivot.name="LivingVoxelBasicAttackProp";
  const basicPropGeometry=new THREE.BoxGeometry(1,1,1);
  const basicPropMaterial=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.48,metalness:.18});
  const basicOrbMesh=new THREE.InstancedMesh(basicPropGeometry,basicPropMaterial,22);
  const basicSpearMesh=new THREE.InstancedMesh(basicPropGeometry,basicPropMaterial,19);
  basicOrbMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  basicSpearMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const propDummy=new THREE.Object3D(),propColor=new THREE.Color();
  let basicSpearThrown=false,basicOrbThrown=false,basicOrbMaterialize=1;
  const orbPalette=[0x4d83c9,0x68c8df,0x8c7be1,0xc0e9f2];
  for(let n=0;n<22;n++){
    const a=n*2.399963,r=n===0?.025:.075+Math.sqrt(n/22)*.16;
    const y=Math.sin(a*1.7)*.105,z=Math.cos(a*1.3)*.10;
    const size=.075+(n%4)*.014;
    propDummy.position.set(Math.cos(a)*r,y,z);propDummy.scale.setScalar(size);propDummy.rotation.set(a*.2,a*.4,a*.3);propDummy.updateMatrix();
    basicOrbMesh.setMatrixAt(n,propDummy.matrix);propColor.setHex(orbPalette[n%orbPalette.length]);basicOrbMesh.setColorAt(n,propColor);
  }
  const spearParts=[
    [0,0,-.52,.085,0x5c513f],[0,0,-.34,.075,0x806b4e],[0,0,-.16,.07,0x9a8056],
    [0,0,.02,.075,0x806b4e],[0,0,.20,.075,0x6d5b45],[0,0,.38,.085,0x9d8a69],
    [0,0,.54,.105,0xc4c6b7],[0,0,.68,.095,0xd7e2dc],[0,0,.80,.075,0xe5eee8],
    [-.09,0,.50,.07,0x9aa99f],[.09,0,.50,.07,0x9aa99f],
    [-.055,0,-.28,.06,0x9b8058],[.055,0,-.28,.06,0x9b8058],
    [-.05,0,.24,.055,0x9b8058],[.05,0,.24,.055,0x9b8058],
    [0,.055,-.05,.05,0x74815b],[0,-.055,-.05,.05,0x74815b],
    [0,.04,.62,.045,0xd5e6dc],[0,-.04,.62,.045,0xd5e6dc]
  ];
  for(let n=0;n<spearParts.length;n++){
    const p=spearParts[n];propDummy.position.set(p[0],p[1],p[2]);propDummy.scale.setScalar(p[3]);propDummy.rotation.set(0,0,0);propDummy.updateMatrix();
    basicSpearMesh.setMatrixAt(n,propDummy.matrix);propColor.setHex(p[4]);basicSpearMesh.setColorAt(n,propColor);
  }
  for(const propMesh of [basicOrbMesh,basicSpearMesh]){propMesh.frustumCulled=false;propMesh.instanceMatrix.needsUpdate=true;if(propMesh.instanceColor)propMesh.instanceColor.needsUpdate=true;basicPropPivot.add(propMesh)}
  group.add(basicPropPivot);
  basicOrbMesh.visible=classKey==="mage";basicSpearMesh.visible=classKey==="archer";
  basicPropPivot.visible=classKey==="mage"||classKey==="archer";
  group.userData.basicPropPivot=basicPropPivot;
  group.userData.throwBasicSpear=function(worldPosition,worldQuaternion){
    if(classKey!=="archer"||basicSpearThrown)return null;
    const parent=group.parent;if(!parent)return null;
    basicPropPivot.remove(basicSpearMesh);parent.add(basicSpearMesh);
    basicSpearMesh.position.copy(worldPosition);basicSpearMesh.quaternion.copy(worldQuaternion);
    basicSpearMesh.scale.set(1,1.12,1);basicSpearMesh.visible=true;basicSpearThrown=true;
    return basicSpearMesh;
  };
  group.userData.returnBasicSpear=function(){
    if(classKey!=="archer"||!basicSpearThrown)return false;
    if(basicSpearMesh.parent)basicSpearMesh.parent.remove(basicSpearMesh);
    basicPropPivot.add(basicSpearMesh);basicSpearMesh.position.set(0,0,0);
    basicSpearMesh.quaternion.identity();basicSpearMesh.scale.set(1,1,1);
    basicSpearMesh.visible=true;basicSpearThrown=false;return true;
  };
  group.userData.isBasicSpearThrown=()=>basicSpearThrown;
  group.userData.throwBasicOrb=function(worldPosition,worldQuaternion){
    if(classKey!=="mage"||basicOrbThrown)return null;
    const parent=group.parent;if(!parent)return null;
    basicPropPivot.remove(basicOrbMesh);parent.add(basicOrbMesh);
    basicOrbMesh.position.copy(worldPosition);basicOrbMesh.quaternion.copy(worldQuaternion);
    basicOrbMesh.scale.setScalar(1);basicOrbMesh.visible=true;basicOrbThrown=true;basicOrbMaterialize=1;
    return basicOrbMesh;
  };
  group.userData.returnBasicOrb=function(){
    if(classKey!=="mage"||!basicOrbThrown)return false;
    if(basicOrbMesh.parent)basicOrbMesh.parent.remove(basicOrbMesh);
    basicPropPivot.add(basicOrbMesh);basicOrbMesh.position.set(0,0,0);
    basicOrbMesh.quaternion.identity();basicOrbMesh.scale.setScalar(.001);
    basicOrbMesh.visible=true;basicOrbThrown=false;basicOrbMaterialize=0;return true;
  };
  group.userData.isBasicOrbThrown=()=>basicOrbThrown;

  group.userData.modules=[];
  group.userData.attachVoxelModule=function(module,socket="back"){
    const anchor=group.userData.voxelSockets[socket]||group.userData.voxelSockets.back;
    module.position.copy(anchor);
    group.add(module);
    group.userData.modules.push({module,socket});
    return module;
  };

  let action="",lastAction="",actionTime=0,actionDuration=.55,actionStrength=0,actionHitDirection={x:0,z:1},gaitPhase=0,gaitBlend=0,runBlendSmooth=0,actionPhases=null,settleTime=0;
  const settleDuration=.18;
  const debrisPosition=new Float32Array(preset.count*3),debrisVelocity=new Float32Array(preset.count*3);
  const debrisSettled=new Uint8Array(preset.count),debrisBounces=new Uint8Array(preset.count);
  let debrisActive=false,debrisElapsed=0,respawnActive=false,respawnElapsed=0;
  const smooth01=v=>{v=THREE.MathUtils.clamp(v,0,1);return v*v*(3-2*v)};
  group.userData.setAction=function(name,strength=1,duration=.55,phaseProfile=null,hitDirection=null){
    const wasDead=debrisActive;
    action=name;lastAction=name;actionTime=duration;actionDuration=duration;actionStrength=strength;settleTime=0;
    if(hitDirection&&Number.isFinite(hitDirection.x)&&Number.isFinite(hitDirection.z)){const length=Math.hypot(hitDirection.x,hitDirection.z)||1;actionHitDirection={x:hitDirection.x/length,z:hitDirection.z/length}}else actionHitDirection={x:0,z:1};
    actionPhases=phaseProfile?{windup:THREE.MathUtils.clamp(phaseProfile.windup,.06,.78),release:THREE.MathUtils.clamp(phaseProfile.release,.2,.94)}:null;
    if(name==="death"&&!wasDead){
      debrisActive=true;debrisElapsed=0;respawnActive=false;
      for(let i=0;i<preset.count;i++){
        const ix=i*3,px=base[ix],py=base[ix+1],pz=base[ix+2],phase=phases[i];
        debrisPosition[ix]=px;debrisPosition[ix+1]=py;debrisPosition[ix+2]=pz;
        debrisSettled[i]=0;debrisBounces[i]=0;
        // Preserve the original outward breakup, but halve its horizontal
        // impulse and lift so the body opens into a compact, readable heap.
        const radial=Math.hypot(px,pz)||.001;
        const burst=.65+(phase/(Math.PI*2))*.9;
        debrisVelocity[ix]=(px/radial*.775+Math.sin(phase*1.7)*.55)*burst;
        debrisVelocity[ix+1]=(.725+Math.abs(Math.sin(phase)))*burst;
        debrisVelocity[ix+2]=(pz/radial*.775+Math.cos(phase*1.3)*.55)*burst;
      }
    }else if(name==="respawn"){
      debrisActive=false;respawnActive=true;respawnElapsed=0;
    }
  };
  group.userData.getAction=()=>actionTime>0?action:"";
  group.userData.update=function(dt,time,locomotion=0,turning=0){
    const actionWasActive=actionTime>0;
    actionTime=Math.max(0,actionTime-dt);
    if(actionWasActive&&actionTime===0)settleTime=settleDuration;
    else if(actionTime===0)settleTime=Math.max(0,settleTime-Math.max(0,dt));
    const inSettle=actionTime===0&&settleTime>0;
    const actionProgress=actionDuration>0?THREE.MathUtils.clamp(1-actionTime/actionDuration,0,1):1;
    const actionFade=actionTime>0?Math.sin(Math.PI*actionProgress):0;
    const activeAction=actionTime>0?action:inSettle?lastAction:"";
    const windupPhase=actionPhases?.windup??.30,releasePhase=actionPhases?.release??.54;
    const anticipation=1-smooth01(actionProgress/windupPhase);
    const strike=actionPhases
      ?smooth01((actionProgress-windupPhase*.72)/Math.max(.06,releasePhase-windupPhase*.72))*(1-smooth01((actionProgress-releasePhase)/.16))
      :smooth01((actionProgress-.22)/.20)*(1-smooth01((actionProgress-.54)/.20));
    const followThrough=actionPhases
      ?smooth01((actionProgress-releasePhase)/.14)*(1-smooth01((actionProgress-(releasePhase+.22))/.16))
      :smooth01((actionProgress-.40)/.20)*(1-smooth01((actionProgress-.78)/.18));
    const recovery=actionPhases
      ?smooth01((actionProgress-releasePhase)/Math.max(.12,1-releasePhase))
      :smooth01((actionProgress-.62)/.38);
    // Keep the final recovery pose alive for a brief tail after the gameplay
    // animation timer ends, then blend it smoothly back into the idle motion.
    const recoveryBlend=actionTime>0?recovery:smooth01(settleTime/settleDuration);
    const isAttack=activeAction.startsWith("attack");
    const attackStyle=isAttack?(activeAction.split("-")[1]||"fighter"):"";
    const attackVariant=isAttack?Number(activeAction.split("-")[2]||0)%3:0;
    const isCast=activeAction==="cast"||activeAction==="channel"||activeAction.startsWith("cast-")||activeAction.startsWith("channel-");
    const castType=isCast?(activeAction.includes("-")?activeAction.slice(activeAction.indexOf("-")+1):"generic"):"";
    const fanWeaponAction=isCast&&castType==="fan";
    const bowCast=["pierce","shards","volley","falcon"].includes(castType);
    const basicAttackAction=isAttack&&attackStyle===classKey;
    const basicRelease=basicAttackAction?(strike*.76+followThrough*.24):0;
    const basicReady=classKey==="mage"||classKey==="archer";
    const fanSweepProgress=fanWeaponAction?THREE.MathUtils.clamp((actionProgress-windupPhase)/Math.max(.05,1-windupPhase),0,1):0;
    const fanArmSweep=fanWeaponAction?Math.sin(fanSweepProgress*Math.PI*4):0;
    if(fanWeaponAction){
      const buildProgress=actionTime>0?smooth01(actionProgress/windupPhase):1-smooth01(settleTime/settleDuration);
      // The sword is driven by a shoulder-led two-pass sweep, not by wrist rotation alone.
      const swingAngle=-1.02+fanArmSweep*.72;
      fanWeaponPivot.visible=buildProgress>.015;
      fanWeaponPivot.position.set(skeleton.rightWrist.x+.035,skeleton.rightWrist.y+.035,skeleton.rightWrist.z);
      fanWeaponPivot.rotation.set(-.38,0,actionTime>0&&actionProgress<windupPhase?-.98+buildProgress*.24:swingAngle);
      fanWeaponPivot.scale.set(.92,Math.max(.001,buildProgress),.92);
    }else{
      fanWeaponPivot.visible=false;
      fanWeaponPivot.scale.set(.92,.001,.92);
    }


    const channelCast=["storm","gravity","moon","bulwark","frost","ice","freeze","heal","mend","renew","iron"].includes(castType);
    const sweepCast=["fan","blood","quake","thundergrip","ram","chain","huntdash","retreat","rift"].includes(castType);
    const projectileCast=["fireball","pierce","net","shards","volley","ricochet","chainbolt","spark","mark","falcon"].includes(castType);
    const movementCast=["mirror","ghoststep"].includes(castType);
    // Mage spell families share the same skill timing, but have distinct full-body
    // preparation/release accents: orb launch, sigil shaping, chain snap, rift cut,
    // gravity gather/slam and sustained restorative/elemental channels.
    const mageOrbCast=["fireball","frost","ice","ricochet"].includes(castType);
    const mageSigilCast=["moon","storm"].includes(castType);
    const mageChainCast=["spark","chainbolt"].includes(castType);
    const mageRiftCast=castType==="rift";
    const mageGravityCast=castType==="gravity";
    const mageSustainCast=["freeze","heal","mend","renew"].includes(castType);
    const mageSpellCast=classKey==="mage"&&isCast&&!bowCast&&!movementCast;
    // Fighter-only choreography for defensive casts and committed chain/sweep actions.
    const fighterBraceCast=classKey==="fighter"&&isCast&&["iron","bulwark","thundergrip"].includes(castType);
    const fighterChainCast=classKey==="fighter"&&isCast&&castType==="chain";
    const fighterDriveCast=classKey==="fighter"&&isCast&&["blood","quake","ram","huntdash"].includes(castType);
    const fighterBracePrep=fighterBraceCast?anticipation:0;
    const fighterBraceRelease=fighterBraceCast?(strike*.62+followThrough*.38):0;
    const fighterDrivePrep=fighterDriveCast?anticipation:0;
    const fighterDriveRelease=fighterDriveCast?(strike*.72+followThrough*.28):0;
    const mageGather=mageSpellCast?anticipation*(mageGravityCast?.12:mageSigilCast?.075:.045):0;
    const mageRelease=mageSpellCast?(strike*.72+followThrough*.28):0;
    const slamCast=["quake","gravity"].includes(castType);
    const castLiftAmount=isCast?(channelCast ? .72 : projectileCast ? .24 : .12):0;
    // Distinct release gestures for the existing skill families. Values shape
    // presentation only; skill mechanics and their timing remain authoritative.
    const castGesture=({
      fireball:{reach:1.18,shoulder:1.12,elbow:.92,wrist:1.28,twist:1.08,brace:.72},
      pierce:{reach:1.30,shoulder:1.18,elbow:.72,wrist:1.12,twist:1.16,brace:.88},
      net:{reach:.86,shoulder:.92,elbow:1.18,wrist:.82,twist:.78,brace:.72},
      shards:{reach:.94,shoulder:.88,elbow:1.24,wrist:1.18,twist:.72,brace:.58},
      ricochet:{reach:1.08,shoulder:1.02,elbow:1.12,wrist:1.34,twist:1.02,brace:.62},
      chainbolt:{reach:1.02,shoulder:1.08,elbow:.94,wrist:1.42,twist:.94,brace:.66},
      spark:{reach:.78,shoulder:.82,elbow:1.16,wrist:1.52,twist:.62,brace:.45},
      mark:{reach:.90,shoulder:.88,elbow:1.20,wrist:1.34,twist:.70,brace:.52},
      volley:{reach:1.12,shoulder:1.10,elbow:1.08,wrist:1.08,twist:.94,brace:1.05},
      falcon:{reach:1.22,shoulder:1.14,elbow:.98,wrist:1.16,twist:1.02,brace:1.12},
      storm:{reach:.82,shoulder:.92,elbow:1.18,wrist:.72,twist:1.22,brace:1.16},
      gravity:{reach:.90,shoulder:1.02,elbow:1.12,wrist:.78,twist:1.18,brace:1.28},
      moon:{reach:.92,shoulder:.88,elbow:1.10,wrist:1.24,twist:.86,brace:.62},
      bulwark:{reach:.70,shoulder:.82,elbow:1.24,wrist:.62,twist:.74,brace:1.42},
      frost:{reach:.96,shoulder:.94,elbow:1.12,wrist:1.18,twist:.92,brace:.82},
      ice:{reach:.96,shoulder:.94,elbow:1.12,wrist:1.18,twist:.92,brace:.82},
      freeze:{reach:.84,shoulder:.90,elbow:1.16,wrist:1.08,twist:.96,brace:.94},
      heal:{reach:.78,shoulder:.86,elbow:1.28,wrist:1.34,twist:.64,brace:.48},
      mend:{reach:.76,shoulder:.84,elbow:1.30,wrist:1.28,twist:.62,brace:.46},
      renew:{reach:.82,shoulder:.88,elbow:1.22,wrist:1.30,twist:.68,brace:.52},
      iron:{reach:.72,shoulder:.84,elbow:1.18,wrist:.66,twist:.80,brace:1.32},
      fan:{reach:1.12,shoulder:1.14,elbow:1.02,wrist:1.12,twist:1.34,brace:.82},
      blood:{reach:1.16,shoulder:1.20,elbow:.92,wrist:1.02,twist:1.42,brace:1.02},
      quake:{reach:1.02,shoulder:1.12,elbow:.96,wrist:.72,twist:1.28,brace:1.48},
      thundergrip:{reach:1.08,shoulder:1.12,elbow:.94,wrist:1.06,twist:1.22,brace:1.08},
      ram:{reach:1.18,shoulder:1.16,elbow:.90,wrist:.82,twist:1.26,brace:1.44},
      chain:{reach:1.06,shoulder:1.04,elbow:1.08,wrist:1.26,twist:1.16,brace:.94},
      huntdash:{reach:1.12,shoulder:1.06,elbow:.96,wrist:.92,twist:1.02,brace:1.20},
      retreat:{reach:.88,shoulder:.92,elbow:1.12,wrist:.86,twist:.82,brace:1.10},
      rift:{reach:.96,shoulder:1.02,elbow:1.10,wrist:1.22,twist:1.30,brace:.82},
      mirror:{reach:.92,shoulder:.96,elbow:1.08,wrist:1.10,twist:.86,brace:.74},
      ghoststep:{reach:1.04,shoulder:1.02,elbow:.98,wrist:.92,twist:.90,brace:1.08}
    })[castType]||{reach:1,shoulder:1,elbow:1,wrist:1,twist:1,brace:1};

    const stride=THREE.MathUtils.clamp(locomotion,0,1);
    const turnBlend=THREE.MathUtils.clamp(turning,0,1);
    const mobility=preset.mobility;
    const runTarget=THREE.MathUtils.clamp((stride-.72)/.28,0,1);
    const walkTarget=THREE.MathUtils.clamp((stride-.035)/.48,0,1)*(1-runTarget*.18);
    const blendDt=Math.max(0,Math.min(dt,.05));
    gaitBlend+=(walkTarget-gaitBlend)*(1-Math.exp(-blendDt*(walkTarget>gaitBlend?10:7)));
    runBlendSmooth+=(runTarget-runBlendSmooth)*(1-Math.exp(-blendDt*8));
    const runBlend=runBlendSmooth;
    const idle=Math.max(0,1-gaitBlend);
    const gaitFrequency=1.25+runBlend*.70;
    gaitPhase+=blendDt*Math.PI*2*gaitFrequency*gaitBlend;
    const cycle=((gaitPhase/(Math.PI*2))%1+1)%1;
    const sampleCurve=(keys,p)=>{for(let k=1;k<keys.length;k++){if(p<=keys[k][0]){const a=keys[k-1],b=keys[k],t=THREE.MathUtils.clamp((p-a[0])/(b[0]-a[0]),0,1),e=t*t*(3-2*t);return a[1]+(b[1]-a[1])*e}}return keys[keys.length-1][1]};
    const legCurves=[
      [[0,25],[.08,20],[.30,5],[.50,-10],[.62,-10],[.75,10],[.87,25],[1,25]],
      [[0,5],[.08,15],[.30,5],[.50,8],[.62,35],[.75,60],[.87,25],[1,5]],
      [[0,0],[.08,-8],[.30,5],[.50,12],[.62,18],[.75,5],[.87,0],[1,0]]
    ];
    if(basicReady){
      const readyWalk=gaitBlend||0,gait=Math.sin(gaitPhase),gaitAmp=gaitBlend*(.72+runBlend*.28);
      const bowRelease=bowCast?(strike*.72+followThrough*.28):0,castSettle=isCast?recoveryBlend:0;
      const release=basicAttackAction?THREE.MathUtils.clamp(basicRelease,0,1):0;
      const throwDip=basicAttackAction&&classKey!=="archer"?Math.sin(Math.PI*smooth01(THREE.MathUtils.clamp((actionProgress-.16)/.68,0,1))):0;
      const propVisible=THREE.MathUtils.clamp(1-throwDip*.97,0,1)*(activeAction==="death"||activeAction==="respawn"?0:1)*(classKey==="archer"&&basicSpearThrown?0:1);
      basicPropPivot.visible=propVisible>.025;
      // Keep the weapon anchored to the articulated right wrist.
      const rs=skeleton.rightShoulder,re=skeleton.rightElbow,rw=skeleton.rightWrist;
      const armSwing=gait*gaitAmp,readyArm=basicReady&&!isAttack&&!isCast?(classKey==="mage"?.30:.13):0;
      const prep=isAttack?anticipation*(classKey==="fighter"?.48:.30):0;
      const drive=isAttack?strike*(classKey==="fighter"?-.78:classKey==="archer"?(attackVariant===2?-.58:-.42):(attackVariant===1?-.72:attackVariant===2?-.46:-.58)):0;
      const cdrive=isCast?(projectileCast?strike*.48:sweepCast?strike*.66:followThrough*.18)*castGesture.reach:0;
      const sp=armSwing*.14+prep*.22+drive+castLiftAmount*(channelCast ? .48 : .20)+cdrive+readyArm+(bowCast ? .78*(anticipation*.92+strike*.12-followThrough*.10):0)+(isAttack?recoveryBlend*(classKey==="fighter"?.075:.04):0)+(isCast?castSettle*(classKey==="fighter"?.065:classKey==="archer"?.035:-.018):0)+(mageSpellCast?(mageGather*(mageGravityCast?-.62:mageSigilCast?-.34:-.20)+mageRelease*(mageOrbCast?.42:mageChainCast?.52:mageRiftCast?.46:mageGravityCast?.30:mageSigilCast?.20:mageSustainCast?.12:.16)):0);
      const sa=armSwing*.24+(bowCast ? .22*(anticipation*.72+bowRelease*.28):0)+(isAttack?(prep*.32+drive*.48+recoveryBlend*.055):0)+(isCast?(castLiftAmount*.30*castGesture.shoulder+cdrive*.28)+castSettle*(classKey==="mage"?-.055:classKey==="archer"?.025:.045):0)+(mageSpellCast?(mageGather*(mageGravityCast?.28:mageSigilCast?.42:.18)+mageRelease*(mageRiftCast?.44:mageChainCast?.28:mageOrbCast?.20:mageSigilCast?.12:.08)):0);
      const ea=.10+armSwing*.08+(basicReady&&!isAttack&&!isCast?(classKey==="mage"?.78:.48):0)+(bowCast ? .86*anticipation-.16*bowRelease:0)+(isAttack?(prep*.62-strike*.58+followThrough*.14+recoveryBlend*.18):0)+(isCast?(bowCast?.72*anticipation:channelCast?-.54*castLiftAmount*castGesture.elbow:projectileCast?-.34*castLiftAmount*castGesture.elbow-.32*strike*castGesture.elbow:sweepCast?-.22*castLiftAmount*castGesture.elbow-.18*strike*castGesture.elbow:-.22*castLiftAmount*castGesture.elbow)+castSettle*(classKey==="mage"?-.045:classKey==="archer"?.075:.12):0)+(mageSpellCast?(mageGather*(mageGravityCast?.46:mageSigilCast?.30:.20)+mageRelease*(mageChainCast?.34:mageOrbCast?.22:mageRiftCast?.30:mageSustainCast?-.12:.12)):0);
      const rx=(p,o,a)=>{const dy=p.y-o.y,dz=p.z-o.z,c=Math.cos(a),n=Math.sin(a);return new THREE.Vector3(p.x,o.y+dy*c-dz*n,o.z+dy*n+dz*c)};
      const rz=(p,o,a)=>{const dx=p.x-o.x,dy=p.y-o.y,c=Math.cos(a),n=Math.sin(a);return new THREE.Vector3(o.x+dx*c-dy*n,o.y+dx*n+dy*c,p.z)};
      let wristPose=rz(rx(rw,rs,sp),rs,sa),elbowPose=rz(rx(re,rs,sp),rs,sa);
      wristPose=rx(wristPose,elbowPose,ea);
      basicPropPivot.position.set(wristPose.x+(classKey==="mage"?.075:.10),wristPose.y+(classKey==="mage"?.12:.08),wristPose.z+(classKey==="mage"?.20:.13));
      basicPropPivot.rotation.set(sp*.34+(classKey==="mage"?-.24:-.10),classKey==="mage"?.18:-.12,sa*.55+ea*.30+(classKey==="mage"?-.18:-.32));
      const propScale=classKey==="mage" ? .92+.10*Math.sin(time*3.1):.94+.035*Math.sin(time*2.2);
      basicPropPivot.scale.setScalar(propScale*Math.max(.001,propVisible));
      if(classKey==="mage"&&basicOrbMaterialize<1){
        basicOrbMaterialize=Math.min(1,basicOrbMaterialize+Math.max(0,dt)/.22);
        const e=basicOrbMaterialize*basicOrbMaterialize*(3-2*basicOrbMaterialize);
        basicOrbMesh.scale.setScalar(Math.max(.001,e));
      }
      if(classKey==="mage"){
        basicOrbMesh.visible=basicOrbThrown||propVisible>.025;basicSpearMesh.visible=false;
      }else{
        basicOrbMesh.visible=false;basicSpearMesh.visible=basicSpearThrown||propVisible>.025;
      }
    }else basicPropPivot.visible=false;
    // Advance the death clock once per frame (not once per particle).
    if(debrisActive)debrisElapsed=Math.min(12,debrisElapsed+Math.max(0,dt));
    for(let i=0;i<preset.count;i++){
      const ix=i*3,bx=base[ix],by=base[ix+1],bz=base[ix+2],phase=phases[i];
      const normalizedY=by/h,part=regionFor[i];
      const wave=Math.sin(time*(2.1+mobility*3.2)+phase+normalizedY*5.2);
      const fine=Math.sin(time*(4.4+mobility*5.4)+phase*1.7);
      const gaitRate=gaitFrequency*2*Math.PI;
      const gait=Math.sin(gaitPhase);
      const gaitOpposite=-gait;
      const gaitAmp=gaitBlend*(.72+runBlend*.28);
      const isLeg=part==="leftLeg"||part==="rightLeg";
      const isArm=part==="leftArm"||part==="rightArm";
      const isCore=part==="core"||part==="halo"||part==="head";
      // Keep leg particles calm: the gait drives the limb, while only a tiny local shimmer remains.
      const particleMotion=isLeg?.22:1;
      const secondaryWave=Math.sin(time*(3.1+mobility*2.8)+phase*1.35-normalizedY*2.1);
      let x=bx+wave*mobility*.009*particleMotion+fine*mobility*.004*particleMotion+secondaryWave*mobility*.0025*(isArm?1:.28);
      let y=by+wave*mobility*.007*particleMotion+fine*mobility*.003*particleMotion+secondaryWave*mobility*.002*(isArm?1:.22);
      let z=bz+Math.cos(time*(2.5+mobility*3)+phase)*mobility*.007*particleMotion+secondaryWave*mobility*.0028*(isArm?1:.32);
      if(debrisActive){
        const delay=(phase/(Math.PI*2))*.075;
        const ds=preset.cube*scales[i];
        if(debrisElapsed>delay&&!debrisSettled[i]){
          // Substep gravity and floor collision so low frame rates cannot tunnel
          // particles through the arena floor. There is deliberately no timeout:
          // every cube keeps simulating until it has physically settled.
          const stepCount=Math.max(1,Math.min(5,Math.ceil(Math.max(0,dt)/.016)));
          const step=Math.max(0,dt)/stepCount;
          for(let sub=0;sub<stepCount;sub++){
            debrisVelocity[ix+1]-=9.4*step;
            debrisPosition[ix]+=debrisVelocity[ix]*step;
            debrisPosition[ix+1]+=debrisVelocity[ix+1]*step;
            debrisPosition[ix+2]+=debrisVelocity[ix+2]*step;
            const floorY=ds*.866;
            if(debrisPosition[ix+1]<=floorY){
              debrisPosition[ix+1]=floorY;
              if(debrisBounces[i]===0&&Math.abs(debrisVelocity[ix+1])>.34){
                debrisVelocity[ix+1]=-debrisVelocity[ix+1]*.11;
                debrisBounces[i]=1;
              }else debrisVelocity[ix+1]=0;
              debrisVelocity[ix]*=.62;debrisVelocity[ix+2]*=.62;
            }
            debrisVelocity[ix]*=.982;debrisVelocity[ix+2]*=.982;
          }
          const horizontalSpeed=Math.hypot(debrisVelocity[ix],debrisVelocity[ix+2]);
          if(debrisPosition[ix+1]<=ds*.866+.0005&&Math.abs(debrisVelocity[ix+1])<.025&&horizontalSpeed<.035){
            debrisPosition[ix+1]=ds*.866;
            debrisVelocity[ix]=0;debrisVelocity[ix+1]=0;debrisVelocity[ix+2]=0;
            debrisSettled[i]=1;
          }
        }
        x=debrisPosition[ix];y=debrisPosition[ix+1];z=debrisPosition[ix+2];
        dummy.position.set(x,y,z);
        const tumble=debrisSettled[i]?0:Math.max(0,1-debrisElapsed*.9);
        dummy.rotation.set(phase*.12+debrisElapsed*tumble*1.6,phase*.08+debrisElapsed*tumble*.9,phase*.10+debrisElapsed*tumble*1.3);
        dummy.scale.set(ds/preset.cube,ds/preset.cube,ds/preset.cube);
        dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);
        continue;
      }
      if(respawnActive){
        respawnElapsed=Math.min(actionDuration,respawnElapsed+dt);
        const rp=smooth01(respawnElapsed/Math.max(.01,actionDuration));
        x=bx*(.12+.88*rp);
        y=.035+((phase%(Math.PI*2))/(Math.PI*2))*.045*(1-rp)+by*rp;
        z=bz*(.12+.88*rp);
        dummy.position.set(x,y,z);
        dummy.rotation.set(phase*(1-rp)+wave*.04,phase*.6*(1-rp),phase*1.2*(1-rp));
        const rs=preset.cube*scales[i]*(.18+.82*rp);
        dummy.scale.set(rs/preset.cube,rs/preset.cube,rs/preset.cube);
        dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);
        continue;
      }
      // Joint-driven limb articulation: particles are projected onto anatomical segments.
      const rotateZ=(px,py,pz,pivot,angle)=>{const dx=px-pivot.x,dy=py-pivot.y,c=Math.cos(angle),sn=Math.sin(angle);return [pivot.x+dx*c-dy*sn,pivot.y+dx*sn+dy*c,pz]};
      const rotateX=(px,py,pz,pivot,angle)=>{const dy=py-pivot.y,dz=pz-pivot.z,c=Math.cos(angle),sn=Math.sin(angle);return [px,pivot.y+dy*c-dz*sn,pivot.z+dy*sn+dz*c]};
      if(isArm){
        const left=part==="leftArm",prefix=left?"left":"right";
        const shoulder=skeleton[prefix+"Shoulder"],elbow=skeleton[prefix+"Elbow"],wrist=skeleton[prefix+"Wrist"];
        const vx=wrist.x-shoulder.x,vy=wrist.y-shoulder.y;
        const t=THREE.MathUtils.clamp(((bx-shoulder.x)*vx+(by-shoulder.y)*vy)/(vx*vx+vy*vy),0,1);
        const swing=(left?gaitOpposite:gait)*gaitAmp;
        const attackPrep=isAttack?anticipation*(attackStyle==="fighter" ? .48 : .30):0;
        const fighterDrive=attackVariant===1?-.68:attackVariant===2?-.92:-.78;
        const archerDrive=attackVariant===2?-.58:-.42;
        const mageDrive=attackVariant===1?-.72:attackVariant===2?-.46:-.58;
        const attackDrive=isAttack?strike*(attackStyle==="fighter"?fighterDrive:attackStyle==="archer"?archerDrive:mageDrive):0;
        const castLift=castLiftAmount;
        const castDrive=isCast?(projectileCast?strike*.48:sweepCast?strike*.66:followThrough*.18)*castGesture.reach:0;
        const mageCastDrive= mageSpellCast
          ?(mageOrbCast?strike*.62+followThrough*.20:mageChainCast?strike*.78+followThrough*.24:mageRiftCast?strike*.72+followThrough*.30:mageGravityCast?strike*.38+followThrough*.12:mageSigilCast?strike*.30+followThrough*.22:mageSustainCast?followThrough*.24:castDrive)
          :0;
        const bowDraw=isCast&&bowCast?(left?-.34:.78)*(anticipation*.92+strike*.12-followThrough*.10):0;
        const bowRelease=isCast&&bowCast?(strike*.72+followThrough*.28):0;
        const attackRecovery=isAttack?recoveryBlend:0;
        const castSettle=isCast?recoveryBlend:0;
        const readyArm=basicReady&&!left&&!isAttack&&!isCast?(classKey==="mage"?.30:.13):0;
        const shoulderPitch=swing*.14+(attackPrep*.22+attackDrive+castLift*(channelCast ? .48 : .20)+castDrive)*(left?-.48:1)+readyArm+bowDraw+(bowCast&&!left?bowRelease*.12:0)+attackRecovery*(attackStyle==="fighter"?.075:.04)+castSettle*(classKey==="fighter"?.065:classKey==="archer"?.035:-.018)*(left?-.48:1)+(mageSpellCast?(left?-.48:1)*(mageGather*(mageGravityCast?-.62:mageSigilCast?-.34:-.20)+mageRelease*(mageOrbCast?.42:mageChainCast?.52:mageRiftCast?.46:mageGravityCast?.30:mageSigilCast?.20:mageSustainCast?.12:.16)):0)+(fanWeaponAction&&!left?-.20+fanArmSweep*.42:0)+(fighterBraceCast?(left?-.48:1)*(fighterBracePrep*-.26+fighterBraceRelease*.16):0)+(fighterChainCast?(left?-.38:1)*(anticipation*-.12+strike*.30+followThrough*.12):0)+(fighterDriveCast?(left?-.44:1)*(fighterDrivePrep*.16-fighterDriveRelease*.24):0);
        const comboSweep=attackVariant===1?(left?-.20:.34):attackVariant===2?(left?.24:-.12):0;
        const shoulderAngle=swing*.24+(bowCast?(left?-.16:.22)*(anticipation*.72+bowRelease*.28):0)+(isAttack?(attackPrep*.32+attackDrive*.48+attackRecovery*.055+comboSweep*strike):0)+(isCast?(castLift*(channelCast ? .52 : .30)*castGesture.shoulder+castDrive*.28)*(left?.62:1)+castSettle*(classKey==="mage"?-.055:classKey==="archer"?.025:.045)*(left?-.62:1):0)+(mageSpellCast?(left?-.62:1)*(mageGather*(mageGravityCast?.28:mageSigilCast?.42:.18)+mageRelease*(mageRiftCast?.44:mageChainCast?.28:mageOrbCast?.20:mageSigilCast?.12:.08)):0)+((activeAction==="guard"||activeAction==="block")?-.48*actionFade:0)+(fanWeaponAction&&!left?-.10+fanArmSweep*.22:0)+(fighterBraceCast?(left?-.62:1)*(fighterBracePrep*.34-fighterBraceRelease*.18):0)+(fighterChainCast?(left?-.52:1)*(anticipation*-.10+strike*.26+followThrough*.16):0)+(fighterDriveCast?(left?-.58:1)*(fighterDrivePrep*.14-fighterDriveRelease*.20):0);
        const comboElbow=attackVariant===2?-.24:attackVariant===1?.12:0;
        const readyElbow=basicReady&&!left&&!isAttack&&!isCast?(classKey==="mage"?.78:.48):0;
        const fighterPunchElbow=isAttack&&attackStyle==="fighter"?(attackPrep*.82-strike*.78+followThrough*.20+attackRecovery*.18+comboElbow*strike):0;
        const elbowAngle=.10+swing*.08+readyElbow+(bowCast?(left?-.18:.86)*anticipation+(left?.05:-.16)*bowRelease:0)+(isAttack?(attackStyle==="fighter"?fighterPunchElbow:attackPrep*.62-strike*.58+followThrough*.14+attackRecovery*.18+comboElbow*strike):0)+(isCast?(bowCast?(left?-.12:.72)*anticipation:channelCast?-.54*castLift*castGesture.elbow:projectileCast?-.34*castLift*castGesture.elbow-.32*strike*castGesture.elbow:sweepCast?-.22*castLift*castGesture.elbow-.18*strike*castGesture.elbow:-.22*castLift*castGesture.elbow)+castSettle*(classKey==="fighter"?.12:classKey==="archer"?.075:-.045):0)+(mageSpellCast?(left?-.52:1)*(mageGather*(mageGravityCast?.46:mageSigilCast?.30:.20)+mageRelease*(mageChainCast?.34:mageOrbCast?.22:mageRiftCast?.30:mageSustainCast?-.12:.12)):0)+((activeAction==="guard"||activeAction==="block")?-.48*actionFade:0)+(fanWeaponAction&&!left?.94+fanArmSweep*.10:0)+(fighterBraceCast?(left?-.62:1)*(-fighterBracePrep*.28+fighterBraceRelease*.42):0)+(fighterChainCast?(left?-.42:1)*(anticipation*.18-strike*.24-followThrough*.10):0)+(fighterDriveCast?(left?-.46:1)*(fighterDrivePrep*.22-fighterDriveRelease*.30):0);
        let p=rotateX(x,y,z,shoulder,shoulderPitch);
        p=rotateZ(p[0],p[1],p[2],shoulder,shoulderAngle);
        if(t>.42){
          const elbowX=rotateX(elbow.x,elbow.y,0,shoulder,shoulderPitch);
          const elbowPivot=rotateZ(elbowX[0],elbowX[1],0,shoulder,shoulderAngle);
          const elbowT=(t-.42)/.58;
          p=rotateX(p[0],p[1],p[2],{x:elbowPivot[0],y:elbowPivot[1],z:0},elbowAngle*elbowT);
        }
        if(t>.84&&(isAttack||isCast)){
          const wristX=rotateX(wrist.x,wrist.y,0,shoulder,shoulderPitch);
          const wristZ=rotateZ(wristX[0],wristX[1],0,shoulder,shoulderAngle);
          const wristPivot={x:wristZ[0],y:wristZ[1],z:0};
          const wristSnap=isAttack
            ?(attackStyle==="fighter" ? .34 : attackStyle==="archer" ? .22 : .27)*(strike*.72+followThrough*.28)
            :bowCast?(left?-.04:.38)*(anticipation*.22+strike*.52+followThrough*.26)
            :projectileCast ? .26*strike*castGesture.wrist : sweepCast ? .18*followThrough*castGesture.wrist : channelCast ? .08*castLift*castGesture.wrist : 0;
          p=rotateX(p[0],p[1],p[2],wristPivot,(isAttack?strike*.22+followThrough*.12:castDrive*.16));
          p=rotateZ(p[0],p[1],p[2],wristPivot,wristSnap);
        }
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
      if(isLeg&&turnBlend>.01&&gaitBlend<.08){const side=part==="leftLeg"?-1:1;x-=side*turnBlend*.0025*h;z+=turnBlend*.003*h;}
      y+=breath*(normalizedY>.43?1:.35);
      z+=Math.sin(time*1.7+phase)*.008*h*idle;
      if(part==="head"){
        y+=Math.sin(time*1.15+phase*.45)*.0055*h*idle;
        z-=h*(isAttack?(anticipation*.004+strike*.009+followThrough*.003):isCast?castLiftAmount*.004:0);
      }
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
        if(isAttack){
          const side=bx<0?-1:1;
          z+=h*(anticipation*.025-strike*.045-followThrough*.018)*(normalizedY>.42?1:.35);
          x+=side*h*(anticipation*.012-strike*.025)*Math.max(.15,normalizedY);
        }
        if(isCast){
          z-=h*(channelCast ? .018 : projectileCast ? .025 : .012)*castLiftAmount*(normalizedY>.45?1:.25);
          y+=h*(channelCast ? .018 : .008)*castLiftAmount*(normalizedY>.5?1:.2);
        }
      }
      let actionLean=0,actionLift=0,actionTwist=0,actionSpread=0;
      if(isCast){
        const castPower=["storm","quake","blood","gravity"].includes(castType)?1.28:1;
        actionLean=slamCast?(anticipation*-.075+strike*.12-followThrough*.025):(channelCast ? -.025 : .035)*actionFade*castPower;
        if(mageSpellCast){
          actionLean+=mageGravityCast?(mageGather*.11-mageRelease*.15):mageRiftCast?(anticipation*-.055+strike*.085-followThrough*.035):mageSustainCast?-.018*actionFade:mageSigilCast?-.012*actionFade:mageOrbCast?(anticipation*-.025+mageRelease*.045):mageChainCast?(anticipation*-.018+mageRelease*.055):0;
        }
        actionTwist=(sweepCast ? .16 : channelCast ? .045 : .065)*castGesture.twist*(anticipation*.35+strike+followThrough*.25);
        if(fighterBraceCast){actionLean+=fighterBracePrep*.035-fighterBraceRelease*.018;actionTwist+=fighterBracePrep*.035-fighterBraceRelease*.025;}
        if(fighterChainCast){actionLean+=anticipation*-.035+strike*.065-followThrough*.025;actionTwist+=anticipation*-.12+strike*.24+followThrough*.08;}
        if(fighterDriveCast){actionLean+=fighterDrivePrep*-.065+fighterDriveRelease*(castType==="quake"?.16:castType==="ram"?.13:.10);actionTwist+=fighterDrivePrep*-.10+fighterDriveRelease*(castType==="blood"?.30:castType==="huntdash"?.16:.20);}
        if(mageSpellCast)actionTwist+=(mageRiftCast?.19:mageGravityCast?.10:mageChainCast?.055:mageSigilCast?.075:mageOrbCast?.045:mageSustainCast?.025:0)*(anticipation*.30+mageRelease);
        actionLift=normalizedY>.52?(slamCast?(anticipation*-.055+strike*.025)*h:channelCast?followThrough*.10*h:actionFade*.035*h):0;
        if(mageSpellCast&&normalizedY>.5){
          actionLift+=h*(mageGravityCast?(mageGather*-.025+mageRelease*.035):mageSigilCast?(mageGather*.018+mageRelease*.025):mageSustainCast?followThrough*.045:mageOrbCast?mageRelease*.025:mageChainCast?mageRelease*.018:mageRiftCast?mageRelease*.012:0);
        }
        if(arm&&part==="rightArm"){
          z-=actionFade*actionStrength*(channelCast ? .18 : projectileCast ? .34 : .24)*h;
          y+=actionFade*actionStrength*(channelCast ? .16 : projectileCast ? .07 : .10)*h;
          x+=actionFade*(sweepCast ? .055 : .025)*h;
          if(bowCast){z+=anticipation*.08*h-strike*.12*h;y-=anticipation*.035*h}
        }
        if(arm&&part==="leftArm"){
          z-=actionFade*(channelCast ? .16 : sweepCast ? .08 : .10)*h;
          y+=actionFade*(channelCast ? .12 : .045)*h;
          if(bowCast){z-=anticipation*.11*h-strike*.04*h;y+=anticipation*.025*h}
        }
        if(classKey==="fighter"&&arm){
          const right=part==="rightArm";
          if(fighterBraceCast){
            // Iron closes both forearms across the chest; Bulwark opens a broad guard;
            // Thundergrip drives both hands forward into a compact clamp.
            const style=castType==="bulwark"?1:castType==="thundergrip"?2:0;
            const side=right?1:-1;
            const gather=fighterBracePrep,release=fighterBraceRelease;
            x+=side*h*(style===1?gather*.045-release*.025:gather*.020-release*.012);
            z+=h*(style===1?gather*.035-release*.055:style===2?gather*.015-release*.095:gather*.055-release*.020);
            y+=h*(style===1?gather*.045-release*.018:style===2?gather*.010-release*.035:gather*.025-release*.005);
          }else if(fighterChainCast){
            const side=right?1:-1;
            x+=side*h*(anticipation*.035-strike*.020);
            z+=h*(anticipation*.055-strike*.085-followThrough*.025);
            y+=h*(anticipation*.025+strike*.015);
          }else if(fighterDriveCast){
            const side=right?1:-1;
            const sweep=castType==="blood"?.10:castType==="quake"?.025:castType==="ram"?.045:.075;
            x+=side*h*(fighterDrivePrep*.025-fighterDriveRelease*sweep*(right?1:-.55));
            z+=h*(fighterDrivePrep*.045-fighterDriveRelease*(castType==="quake"?.11:.075));
            y+=h*(fighterDrivePrep*.035-fighterDriveRelease*(castType==="quake"?.075:.025));
          }
        }
        // Class identity is expressed through the whole casting silhouette:
        // Fighter anchors and drives, Archer draws a stable line, Mage opens both hands.
        if(arm){
          const isRight=part==="rightArm";
          if(classKey==="fighter"){
            if(isRight){z-=strike*.038*h*castGesture.brace;y+=strike*.012*h}
            else {z+=anticipation*.026*h-strike*.012*h;y-=strike*.012*h}
          }else if(classKey==="archer"){
            if(isRight){z-=strike*.026*h;y+=anticipation*.008*h}
            else {z+=anticipation*.052*h-strike*.018*h;y+=anticipation*.018*h}
          }else{
            const side=isRight?1:-1;
            z-=h*(anticipation*.018+strike*(isRight?.032:.026))*castGesture.reach;
            x+=side*h*(anticipation*.012+strike*.018);
            y+=h*(anticipation*.012+strike*.020);
            if(mageSpellCast){
              const gather=mageGather*(mageGravityCast?1.35:1);
              const release=mageRelease;
              // Both arms first gather toward the chest, then open into the spell's
              // release line; chain spells snap asymmetrically and Rift cuts across.
              x+=side*h*(gather*(mageGravityCast?.018:.010)-release*(mageRiftCast?.026:.012));
              z+=h*(gather*(mageGravityCast?.025:.012)-release*(mageOrbCast?.055:mageRiftCast?.035:mageChainCast?.022:mageSigilCast?-.008:mageSustainCast?-.004:.012));
              y+=h*(gather*(mageGravityCast?-.018:.012)+release*(mageSigilCast?.025:mageSustainCast?.035:mageGravityCast?-.045:.018));
              if(mageChainCast&&isRight)x+=h*release*.022;
              if(mageRiftCast)y-=h*release*.018;
            }
          }
        }
        if(slamCast&&leg){y-=anticipation*.045*h*castGesture.brace;z+=strike*.035*h*castGesture.brace}
        if(classKey==="fighter"&&leg){
          if(fighterBraceCast){y-=fighterBracePrep*.035*h+fighterBraceRelease*.018*h;z+=fighterBraceRelease*.025*h;}
          if(fighterChainCast){y-=anticipation*.018*h;z+=strike*.035*h;}
          if(fighterDriveCast){y-=fighterDrivePrep*.025*h;z+=fighterDriveRelease*(castType==="quake"?.075:.045)*h;}
        }
        if(movementCast){actionLean=anticipation*-.025+strike*.10;actionSpread=.018*actionFade;}
        if(leg&&part==="rightLeg"&&(sweepCast||isAttack))z+=strike*(isAttack&&attackVariant===2?.085:.045)*h;
        if(leg&&part==="leftLeg"&&isAttack)z-=strike*(attackVariant===1?.035:.012)*h;
      }else if(isAttack){
        const power=attackStyle==="fighter"?1.28:attackStyle==="archer" ? .72:1;
        actionLean=(anticipation*-.035+strike*(attackVariant===2?.105:.075)-followThrough*.018)*power;
        actionTwist=(anticipation*-.12+strike*(attackVariant===1?.27:attackVariant===2?.11:.19)+followThrough*.055)*power;
        if(arm&&part==="rightArm"){
          const comboReach=attackVariant===2?.27:attackVariant===1?.17:.22;
          z-=h*actionStrength*(anticipation*.045+strike*comboReach+followThrough*.045)*power;
          y+=h*(anticipation*.025+strike*(attackVariant===2?.075:.018))*power;
          x+=h*(anticipation*.035-strike*(attackVariant===1?.085:.025))*power;
        }
        if(arm&&part==="leftArm"&&attackStyle==="archer"){
          z+=h*(anticipation*.11-strike*.035);
          y+=h*(anticipation*.035);
        }
        if(leg&&part==="rightLeg")z+=h*(anticipation*-.018+strike*.065)*power;
      }else if(activeAction==="hit"||activeAction==="heavyHit"||activeAction==="magicHit"){
        const dy=by-h*.55,verticalLen=Math.hypot(dy,h*.55)||1;
        const power=activeAction==="heavyHit"?1.45:activeAction==="magicHit"?.82:1;
        const classResist=classKey==="fighter"?.78:classKey==="archer"?1.08:.94;
        const push=actionFade*actionStrength*.13*h*power*classResist;
        // Push the whole particle cloud away from the actual attacker, in model-local space.
        x+=actionHitDirection.x*push*.82;
        y+=dy/verticalLen*push*.24;
        z+=actionHitDirection.z*push*.82;
        actionLean=-(classKey==="fighter"?.038:.055)*actionFade*power;
        actionTwist=(bx<0?-1:1)*.10*actionFade*power;
        if(isArm){
          const right=part==="rightArm",side=right?1:-1;
          if(classKey==="fighter"){z+=h*actionFade*(right?-.085:.035);y+=h*actionFade*(right?.035:-.012)}
          else if(classKey==="archer"){z+=h*actionFade*(right?.10:-.065);x+=h*actionFade*side*.035}
          else {z+=h*actionFade*(right?-.035:-.035);y+=h*actionFade*.055}
        }
        if(isLeg){y-=h*actionFade*(classKey==="fighter"?.018:.032);z+=h*actionFade*(part==="rightLeg"?-.018:.018)}
        if(part==="head")y-=h*actionFade*(activeAction==="heavyHit"?.055:.025);
      }else if(activeAction==="dash"||activeAction==="dodge"){
        const fighter=classKey==="fighter",archer=classKey==="archer",mage=classKey==="mage";
        actionLean=actionFade*(fighter?.115:archer?.185:.145);actionSpread=actionFade*(fighter?.018:archer?.035:.065);
        actionTwist=actionFade*(archer?.13:mage?.075:.035);
        z+=actionFade*actionStrength*h*(fighter?.145:archer?.205:.12);
        if(isArm){
          const right=part==="rightArm";
          if(fighter){z-=actionFade*h*(right?.075:.035);y-=actionFade*h*.025}
          else if(archer){z+=actionFade*h*(right?-.095:.065);x+=actionFade*h*(right?.035:-.035)}
          else {z-=actionFade*h*.045;y+=actionFade*h*.035}
        }
        if(leg){y-=actionFade*h*(fighter?.055:archer?.038:.025);z+=actionFade*h*(part==="rightLeg"?.025:-.025)}
        if(mage&&isCore)actionSpread+=actionFade*.025;
      }else if(activeAction==="guard"||activeAction==="block"){
        const fighter=classKey==="fighter",archer=classKey==="archer";
        actionLean=-(fighter?.055:archer?.018:.032)*actionFade;
        if(arm){
          const right=part==="rightArm";
          if(fighter){z-=actionFade*h*(right?.18:.16);y+=actionFade*h*(right?.14:.12);x+=actionFade*h*(right?.025:-.025)}
          else if(archer){z-=actionFade*h*(right?.14:.075);y+=actionFade*h*(right?.09:.035)}
          else {z-=actionFade*h*.13;y+=actionFade*h*.16;x+=actionFade*h*(right?.035:-.035)}
        }
        if(leg)y-=actionFade*h*(fighter?.035:.02);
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
      if(isCore&&(isAttack||isCast)){
        const segment=THREE.MathUtils.clamp((normalizedY-.42)/.34,0,1);
        const classTwist=attackStyle==="fighter"?1.12:attackStyle==="archer" ? .82 : .94;
        const upperBody=actionTwist*(.22+.78*segment)*(isAttack?classTwist:1);
        const pelvisCounter=normalizedY<.60?-actionTwist*.19*THREE.MathUtils.clamp((.60-normalizedY)/.18,0,1):0;
        const headCounter=part==="head"?-actionTwist*.34:0;
        const yaw=upperBody+pelvisCounter+headCounter;
        const cy=Math.cos(yaw),sy=Math.sin(yaw),oldX=x,oldZ=z;
        x=oldX*cy+oldZ*sy;z=-oldX*sy+oldZ*cy;
        // Transfer the centre of mass toward the braced side during wind-up,
        // then let the chest travel past the hips during release.
        if(part==="core"){
          const transfer=(anticipation*.014-strike*.022+followThrough*.006)*h;
          x+=(attackStyle==="archer"?-.35:1)*transfer*(bx<0?-1:1);
          z+=h*(anticipation*.008-strike*.012)*(normalizedY>.55?1:.35);
        }
        if(part==="head")y-=h*(anticipation*.004+strike*.006+followThrough*.002);
      }else if(isLeg&&isAttack){
        x+=actionTwist*by/h*(part==="leftLeg"?-.24:.24);
      }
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
    if(respawnActive&&respawnElapsed>=actionDuration)respawnActive=false;
    mesh.instanceMatrix.needsUpdate=true;
  };
  return group;
}

export const LIVING_VOXEL_PRESETS=PRESETS;
