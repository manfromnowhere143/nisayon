import { Material, Mesh, Plane, Vector3, type Object3D } from "three";

// Camera-only presentation. Keep the baked room source and every piece of
// retained robot geometry untouched.
export function createLabSection(root: Object3D) {
  const shellNames = new Set([
    "Chalk mineral plaster", "Continuous pale vault",
    "Brushed graphite aluminium", "Architectural glazing",
  ]);
  const gardenNames = new Set(["Garden foliage", "Garden trunks", "Distant garden atmosphere"]);
  const shell = new Set<Material>(), garden = new Set<Material>();
  root.traverse(object => {
    if (!(object instanceof Mesh)) return;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const m of materials) {
      if (shellNames.has(m.name)) shell.add(m);
      if (gardenNames.has(object.name)) garden.add(m);
    }
  });
  const roof = new Plane(new Vector3(0, -1, 0), 3);
  const nearX = new Plane(), nearZ = new Plane();
  let previous = "";
  return (cutRoof: boolean, exteriorEye?: Vector3) => {
    const x = exteriorEye && Math.abs(exteriorEye.x) > 4.7 ? Math.sign(exteriorEye.x) : 0;
    const z = exteriorEye && Math.abs(exteriorEye.z) > 9.2 ? Math.sign(exteriorEye.z) : 0;
    const key = `${cutRoof}:${x}:${z}`;
    if (key === previous) return;
    previous = key;
    const near: Plane[] = [];
    if (x) { nearX.setComponents(-x, 0, 0, 4.7); near.push(nearX); }
    if (z) { nearZ.setComponents(0, 0, -z, 9.2); near.push(nearZ); }
    const apply = (materials: Set<Material>, planes: Plane[]) => {
      for (const material of materials) {
        material.clippingPlanes = planes.length ? planes : null;
        material.needsUpdate = true;
      }
    };
    apply(shell, cutRoof ? [roof, ...near] : near);
    apply(garden, near);
  };
}
