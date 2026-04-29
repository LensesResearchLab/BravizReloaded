"""Setup mini dataset using symlinks to avoid copying large files."""

import os
import sys
import sqlite3
import platform
import subprocess

PATIENT_SOURCE = os.path.normpath(r"C:\Users\JUANITA\Tesis\330\330")
DATASET_ROOT = os.path.normpath(r"C:\Users\JUANITA\Tesis\mini_kmc400")
DYNAMIC_ROOT = os.path.normpath(r"C:\Users\JUANITA\Tesis\mini_kmc400_dynamic")
BRAVIZ_ROOT = os.path.normpath(r"C:\Users\JUANITA\Tesis\BravizReloaded")
SUBJECT_ID = "330"


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def make_link(src, dst):
    """Create a hardlink (file) or junction (dir). No admin needed."""
    if os.path.exists(dst):
        return
    if not os.path.exists(src):
        print("  SKIP " + os.path.basename(src))
        return
    try:
        if os.path.isfile(src):
            os.link(src, dst)
        else:
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", dst, src],
                check=True, capture_output=True
            )
        print("  LINK " + os.path.basename(dst))
    except Exception as e:
        print("  FAIL " + os.path.basename(dst) + " : " + str(e))


def link_dir_contents(src_dir, dst_dir, rename_map=None):
    ensure_dir(dst_dir)
    if not os.path.isdir(src_dir):
        print("  SKIP dir " + src_dir)
        return
    for f in os.listdir(src_dir):
        src_path = os.path.join(src_dir, f)
        if os.path.isfile(src_path):
            dst_name = rename_map.get(f, f) if rename_map else f
            make_link(src_path, os.path.join(dst_dir, dst_name))


def setup_freesurfer():
    print("\n--- freeSurfer_Tracula ---")
    base = os.path.join(DATASET_ROOT, "freeSurfer_Tracula", SUBJECT_ID)
    transforms_dir = os.path.join(base, "mri", "transforms")
    ensure_dir(transforms_dir)
    make_link(
        os.path.join(PATIENT_SOURCE, "Surf", "talairach.xfm"),
        os.path.join(transforms_dir, "talairach.xfm")
    )
    surf_dir = os.path.join(base, "surf")
    link_dir_contents(os.path.join(PATIENT_SOURCE, "Surf"), surf_dir)
    label_dir = os.path.join(base, "label")
    ensure_dir(label_dir)
    src_surf = os.path.join(PATIENT_SOURCE, "Surf")
    for f in os.listdir(src_surf):
        if f.endswith(".annot"):
            make_link(os.path.join(src_surf, f), os.path.join(label_dir, f))
    stats_dir = os.path.join(base, "stats")
    link_dir_contents(os.path.join(PATIENT_SOURCE, "Models", "stats"), stats_dir)
    lut_path = os.path.join(DATASET_ROOT, "freeSurfer_Tracula", "FreeSurferColorLUT.txt")
    if not os.path.exists(lut_path):
        print("  GEN  FreeSurferColorLUT.txt")
        generate_lut(lut_path)


def setup_nii():
    print("\n--- nii ---")
    nii_dir = os.path.join(DATASET_ROOT, "nii", SUBJECT_ID)
    ensure_dir(nii_dir)
    make_link(
        os.path.join(PATIENT_SOURCE, "MRI", "330-MRI-full.nii.gz"),
        os.path.join(nii_dir, "MPRAGEmodifiedSENSE.nii.gz")
    )


def setup_slicer_models():
    print("\n--- slicer_models ---")
    dst_dir = os.path.join(DATASET_ROOT, "slicer_models", SUBJECT_ID)
    link_dir_contents(os.path.join(PATIENT_SOURCE, "Models"), dst_dir)
    stats_dir = os.path.join(dst_dir, "stats")
    link_dir_contents(os.path.join(PATIENT_SOURCE, "Models", "stats"), stats_dir)


def setup_tractography():
    print("\n--- tractography_w_cerebellum ---")
    dst_dir = os.path.join(DATASET_ROOT, "tractography_w_cerebellum", SUBJECT_ID)
    rename_map = {
        "streams.vtk": "CaminoTracts.vtk",
        "FA.nii.gz": "fa.nii.gz",
        "FA_mri.nii.gz": "fa_mri.nii.gz",
        "FA_masked.nii.gz": "fa_masked.nii.gz",
        "MD.nii.gz": "md.nii.gz",
        "MD_mri.nii.gz": "md_mri.nii.gz",
        "MD_masked.nii.gz": "md_masked.nii.gz",
    }
    link_dir_contents(os.path.join(PATIENT_SOURCE, "camino"), dst_dir, rename_map)


def setup_spm():
    print("\n--- spm ---")
    src_spm = os.path.join(PATIENT_SOURCE, "spm")
    if not os.path.isdir(src_spm):
        return
    for paradigm in os.listdir(src_spm):
        src_dir = os.path.join(src_spm, paradigm)
        if os.path.isdir(src_dir):
            dst_dir = os.path.join(DATASET_ROOT, "spm", SUBJECT_ID, paradigm)
            link_dir_contents(src_dir, dst_dir)


def setup_database():
    print("\n--- SQLite database ---")
    braviz_data = os.path.join(DYNAMIC_ROOT, "braviz_data")
    ensure_dir(braviz_data)
    db_path = os.path.join(braviz_data, "tabular_data.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON;")
    tables = [
        "CREATE TABLE IF NOT EXISTS subjects (subject INTEGER PRIMARY KEY)",
        "CREATE TABLE IF NOT EXISTS variables (var_idx INTEGER PRIMARY KEY, var_name TEXT UNIQUE, is_real INTEGER)",
        "CREATE TABLE IF NOT EXISTS nom_meta (var_idx INTEGER, label INTEGER, name TEXT, PRIMARY KEY (var_idx, label))",
        "CREATE TABLE IF NOT EXISTS ratio_meta (var_idx INTEGER PRIMARY KEY, min_val REAL, max_val REAL, optimum_val REAL)",
        "CREATE TABLE IF NOT EXISTS var_values (var_idx INTEGER, subject INTEGER, value NUMERIC, PRIMARY KEY (var_idx, subject))",
        "CREATE TABLE IF NOT EXISTS var_descriptions (var_idx INTEGER PRIMARY KEY, description TEXT)",
        "CREATE TABLE IF NOT EXISTS applications (app_idx INTEGER PRIMARY KEY, app_name TEXT UNIQUE)",
        "CREATE TABLE IF NOT EXISTS scenarios (scn_id INTEGER PRIMARY KEY, app_idx INTEGER, scn_name TEXT, scn_desc TEXT, scn_data TEXT, date TEXT)",
        "CREATE TABLE IF NOT EXISTS vars_scenarios (scn_id INTEGER, var_idx INTEGER, PRIMARY KEY (scn_id, var_idx))",
        "CREATE TABLE IF NOT EXISTS subj_samples (sample_idx INTEGER PRIMARY KEY, sample_name TEXT, sample_desc TEXT, sample_data TEXT)",
        "CREATE TABLE IF NOT EXISTS subj_comments (subject INTEGER PRIMARY KEY, comment TEXT)",
        "CREATE TABLE IF NOT EXISTS fiber_bundles (bundle_id INTEGER PRIMARY KEY, bundle_name TEXT, bundle_type INTEGER, bundle_data TEXT)",
        "CREATE TABLE IF NOT EXISTS geom_rois (roi_id INTEGER PRIMARY KEY, roi_name TEXT UNIQUE, roi_type INTEGER, roi_desc TEXT, roi_coords TEXT)",
        "CREATE TABLE IF NOT EXISTS geom_spheres (sphere_id INTEGER PRIMARY KEY, roi_id INTEGER, subject INTEGER, center_x REAL, center_y REAL, center_z REAL, radius REAL)",
        "CREATE TABLE IF NOT EXISTS geom_lines (line_id INTEGER PRIMARY KEY, roi_id INTEGER, subject INTEGER, point1_x REAL, point1_y REAL, point1_z REAL, point2_x REAL, point2_y REAL, point2_z REAL)",
    ]
    for sql in tables:
        conn.execute(sql)
    conn.execute("INSERT OR IGNORE INTO subjects VALUES (330)")
    for name, is_real in [("ubicac",0),("BIRTH_sexo5",0),("WASI_FSIQ_4",1),("BIRTH_peso5",1),("LAT_EdinburgHandedness",0),("Images_codes",1)]:
        conn.execute("INSERT OR IGNORE INTO variables(var_name, is_real) VALUES (?,?)", (name, is_real))
    for var_name, subj, val in [("ubicac",330,1),("BIRTH_sexo5",330,1),("WASI_FSIQ_4",330,100),("BIRTH_peso5",330,3200),("LAT_EdinburgHandedness",330,1),("Images_codes",330,330)]:
        conn.execute("INSERT OR IGNORE INTO var_values (var_idx, subject, value) VALUES ((SELECT var_idx FROM variables WHERE var_name=?), ?, ?)", (var_name, subj, val))
    for var_name, label, name in [("ubicac",1,"Bogota"),("ubicac",3,"Canguro"),("BIRTH_sexo5",1,"Masculino"),("BIRTH_sexo5",2,"Femenino"),("LAT_EdinburgHandedness",1,"Diestro"),("LAT_EdinburgHandedness",3,"Zurdo")]:
        conn.execute("INSERT OR IGNORE INTO nom_meta VALUES ((SELECT var_idx FROM variables WHERE var_name=?), ?, ?)", (var_name, label, name))
    conn.execute("INSERT OR IGNORE INTO applications(app_name) VALUES ('subject_overview')")
    conn.commit()
    conn.close()
    print("  OK   " + db_path)


def setup_config():
    print("\n--- Config files ---")
    from configparser import RawConfigParser
    hosts_file = os.path.join(BRAVIZ_ROOT, "braviz", "applications", "kmc400_hosts.cfg")
    hostname = platform.node()
    config = RawConfigParser()
    config.read(hosts_file)
    if not config.has_section(hostname):
        config.add_section(hostname)
        print("  ADD  [" + hostname + "]")
    else:
        print("  UPD  [" + hostname + "]")
    config.set(hostname, "data root", DATASET_ROOT)
    config.set(hostname, "dynamic data root", DYNAMIC_ROOT)
    config.set(hostname, "memory (mb)", "2000")
    with open(hosts_file, "w") as f:
        config.write(f)

    cfg_path = os.path.join(BRAVIZ_ROOT, "braviz", "readAndFilter", "braviz.cfg")
    cfg = RawConfigParser()
    cfg.read(cfg_path)
    changed = False
    if cfg.get("Defaults", "default_subject") != SUBJECT_ID:
        cfg.set("Defaults", "default_subject", SUBJECT_ID)
        changed = True
        print("  FIX  default_subject -> " + SUBJECT_ID)
    if changed:
        with open(cfg_path, "w") as f:
            cfg.write(f)
    else:
        print("  OK   braviz.cfg")


def generate_lut(path):
    entries = [
        (0,"Unknown",0,0,0,0),(2,"Left-Cerebral-White-Matter",245,245,245,0),
        (3,"Left-Cerebral-Cortex",205,62,78,0),(4,"Left-Lateral-Ventricle",120,18,134,0),
        (5,"Left-Inf-Lat-Vent",196,58,250,0),(7,"Left-Cerebellum-White-Matter",220,248,164,0),
        (8,"Left-Cerebellum-Cortex",230,148,34,0),(10,"Left-Thalamus-Proper",0,118,14,0),
        (11,"Left-Caudate",122,186,220,0),(12,"Left-Putamen",236,13,176,0),
        (13,"Left-Pallidum",12,48,255,0),(14,"3rd-Ventricle",204,182,142,0),
        (15,"4th-Ventricle",42,204,164,0),(16,"Brain-Stem",119,159,176,0),
        (17,"Left-Hippocampus",220,216,20,0),(18,"Left-Amygdala",103,255,255,0),
        (24,"CSF",60,60,60,0),(26,"Left-Accumbens-area",255,165,0,0),
        (28,"Left-VentralDC",165,42,42,0),(30,"Left-vessel",160,32,240,0),
        (31,"Left-choroid-plexus",0,200,200,0),(41,"Right-Cerebral-White-Matter",0,225,0,0),
        (42,"Right-Cerebral-Cortex",205,62,78,0),(43,"Right-Lateral-Ventricle",120,18,134,0),
        (44,"Right-Inf-Lat-Vent",196,58,250,0),(46,"Right-Cerebellum-White-Matter",220,248,164,0),
        (47,"Right-Cerebellum-Cortex",230,148,34,0),(49,"Right-Thalamus-Proper",0,118,14,0),
        (50,"Right-Caudate",122,186,220,0),(51,"Right-Putamen",236,13,176,0),
        (52,"Right-Pallidum",13,48,255,0),(53,"Right-Hippocampus",220,216,20,0),
        (54,"Right-Amygdala",103,255,255,0),(58,"Right-Accumbens-area",255,165,0,0),
        (60,"Right-VentralDC",165,42,42,0),(62,"Right-vessel",160,32,240,0),
        (63,"Right-choroid-plexus",0,200,221,0),(72,"5th-Ventricle",120,190,150,0),
        (77,"WM-hypointensities",200,70,255,0),(78,"non-WM-hypointensities",164,108,226,0),
        (85,"Optic-Chiasm",234,169,30,0),
        (251,"CC_Posterior",0,0,64,0),(252,"CC_Mid_Posterior",0,0,112,0),
        (253,"CC_Central",0,0,160,0),(254,"CC_Mid_Anterior",0,0,208,0),
        (255,"CC_Anterior",0,0,255,0),
        (1000,"ctx-lh-unknown",25,5,25,0),(1001,"ctx-lh-bankssts",25,100,40,0),
        (1002,"ctx-lh-caudalanteriorcingulate",125,100,160,0),
        (1003,"ctx-lh-caudalmiddlefrontal",100,25,0,0),
        (1005,"ctx-lh-cuneus",220,20,100,0),(1006,"ctx-lh-entorhinal",220,20,10,0),
        (1007,"ctx-lh-fusiform",180,220,140,0),(1008,"ctx-lh-inferiorparietal",220,60,220,0),
        (1009,"ctx-lh-inferiortemporal",180,40,120,0),
        (1010,"ctx-lh-isthmuscingulate",140,20,140,0),
        (1011,"ctx-lh-lateraloccipital",20,30,140,0),
        (1012,"ctx-lh-lateralorbitofrontal",35,75,50,0),
        (1013,"ctx-lh-lingual",225,140,140,0),
        (1014,"ctx-lh-medialorbitofrontal",200,35,75,0),
        (1015,"ctx-lh-middletemporal",160,100,50,0),
        (1016,"ctx-lh-parahippocampal",20,220,60,0),
        (1017,"ctx-lh-paracentral",60,220,60,0),
        (1018,"ctx-lh-parsopercularis",220,180,140,0),
        (1019,"ctx-lh-parsorbitalis",20,100,50,0),
        (1020,"ctx-lh-parstriangularis",220,60,20,0),
        (1021,"ctx-lh-pericalcarine",120,100,60,0),
        (1022,"ctx-lh-postcentral",220,20,20,0),
        (1023,"ctx-lh-posteriorcingulate",220,180,220,0),
        (1024,"ctx-lh-precentral",60,20,220,0),
        (1025,"ctx-lh-precuneus",160,140,180,0),
        (1026,"ctx-lh-rostralanteriorcingulate",80,20,140,0),
        (1027,"ctx-lh-rostralmiddlefrontal",75,50,125,0),
        (1028,"ctx-lh-superiorfrontal",20,220,160,0),
        (1029,"ctx-lh-superiorparietal",20,180,140,0),
        (1030,"ctx-lh-superiortemporal",140,220,220,0),
        (1031,"ctx-lh-supramarginal",80,160,20,0),
        (1032,"ctx-lh-frontalpole",100,0,100,0),
        (1033,"ctx-lh-temporalpole",70,70,70,0),
        (1034,"ctx-lh-transversetemporal",150,150,200,0),
        (1035,"ctx-lh-insula",255,192,32,0),
        (2000,"ctx-rh-unknown",25,5,25,0),(2001,"ctx-rh-bankssts",25,100,40,0),
        (2002,"ctx-rh-caudalanteriorcingulate",125,100,160,0),
        (2003,"ctx-rh-caudalmiddlefrontal",100,25,0,0),
        (2005,"ctx-rh-cuneus",220,20,100,0),(2006,"ctx-rh-entorhinal",220,20,10,0),
        (2007,"ctx-rh-fusiform",180,220,140,0),(2008,"ctx-rh-inferiorparietal",220,60,220,0),
        (2009,"ctx-rh-inferiortemporal",180,40,120,0),
        (2010,"ctx-rh-isthmuscingulate",140,20,140,0),
        (2011,"ctx-rh-lateraloccipital",20,30,140,0),
        (2012,"ctx-rh-lateralorbitofrontal",35,75,50,0),
        (2013,"ctx-rh-lingual",225,140,140,0),
        (2014,"ctx-rh-medialorbitofrontal",200,35,75,0),
        (2015,"ctx-rh-middletemporal",160,100,50,0),
        (2016,"ctx-rh-parahippocampal",20,220,60,0),
        (2017,"ctx-rh-paracentral",60,220,60,0),
        (2018,"ctx-rh-parsopercularis",220,180,140,0),
        (2019,"ctx-rh-parsorbitalis",20,100,50,0),
        (2020,"ctx-rh-parstriangularis",220,60,20,0),
        (2021,"ctx-rh-pericalcarine",120,100,60,0),
        (2022,"ctx-rh-postcentral",220,20,20,0),
        (2023,"ctx-rh-posteriorcingulate",220,180,220,0),
        (2024,"ctx-rh-precentral",60,20,220,0),
        (2025,"ctx-rh-precuneus",160,140,180,0),
        (2026,"ctx-rh-rostralanteriorcingulate",80,20,140,0),
        (2027,"ctx-rh-rostralmiddlefrontal",75,50,125,0),
        (2028,"ctx-rh-superiorfrontal",20,220,160,0),
        (2029,"ctx-rh-superiorparietal",20,180,140,0),
        (2030,"ctx-rh-superiortemporal",140,220,220,0),
        (2031,"ctx-rh-supramarginal",80,160,20,0),
        (2032,"ctx-rh-frontalpole",100,0,100,0),
        (2033,"ctx-rh-temporalpole",70,70,70,0),
        (2034,"ctx-rh-transversetemporal",150,150,200,0),
        (2035,"ctx-rh-insula",255,192,32,0),
    ]
    with open(path, "w") as f:
        f.write("#No. Label Name                            R   G   B   A\n\n")
        for idx, name, r, g, b, a in entries:
            f.write("{:<4d} {:<45s} {:>3d} {:>3d} {:>3d} {:>3d}\n".format(idx, name, r, g, b, a))


if __name__ == "__main__":
    print("=" * 50)
    print("  Setup Mini Dataset - Paciente 330")
    print("  Usando hardlinks (sin copiar datos)")
    print("=" * 50)
    print("  Host: " + platform.node())
    print("=" * 50)

    if not os.path.isdir(PATIENT_SOURCE):
        print("ERROR: No existe " + PATIENT_SOURCE)
        sys.exit(1)

    setup_freesurfer()
    setup_nii()
    setup_slicer_models()
    setup_tractography()
    setup_spm()
    setup_database()
    setup_config()

    print("\n" + "=" * 50)
    print("  LISTO!")
    print("=" * 50)
    print("\nPara ejecutar Subject Overview:")
    print("  cd " + BRAVIZ_ROOT)
    print("  python -m braviz.applications.subject_overview.app")
