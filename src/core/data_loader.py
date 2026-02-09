import os
import glob
import numpy as np
import pydicom
import nibabel as nib
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict

@dataclass
class PatientMetadata:
    patient_id: str
    path: str
    data_type: str  # 'DICOM' or 'NIFTI'
    description: str = "No description"
    
    # For caching display info without loading full files
    preview_info: str = ""
    
    # List of available series dictionaries (processed during deep scan)
    series_info: list = None

class DataLoader:
    def __init__(self):
        self.patients: Dict[str, PatientMetadata] = {}

    def scan_directory(self, root_path: str, deep_scan: bool = True) -> List[PatientMetadata]:
        """
        Scans the root directory for patient folders.
        Identifies if they are Raw DICOM or Processed NIfTI.
        If deep_scan is True, it also scans DICOM series headers immediately.
        """
        self.patients = {}
        
        # Get immediate subdirectories
        if not os.path.exists(root_path):
            return []
            
        subdirs = [d for d in os.listdir(root_path) if os.path.isdir(os.path.join(root_path, d))]
        
        for subdir in subdirs:
            full_path = os.path.join(root_path, subdir)
            patient_id = subdir
            
            # Check for Processed (NIfTI) first - usually has MRI folder
            mri_path = os.path.join(full_path, "MRI")
            if os.path.exists(mri_path):
                # Look for the main structural file (usually *full.nii.gz)
                nii_files = glob.glob(os.path.join(mri_path, "*full.nii.gz"))
                if nii_files:
                    self.patients[patient_id] = PatientMetadata(
                        patient_id=patient_id,
                        path=nii_files[0], # Point to the specific .nii.gz file
                        data_type="NIFTI",
                        description=f"Processed MRI Volume"
                    )
                    continue
            
            # Check for Raw DICOM
            dicom_path = os.path.join(full_path, "Dicom")
            if os.path.exists(dicom_path):
                # Check if it contains files
                # Just check one file to confirm it's dicom-like
                files = os.listdir(dicom_path)
                if files:
                    meta = PatientMetadata(
                        patient_id=patient_id,
                        path=dicom_path, # Point to the folder
                        data_type="DICOM",
                        description="Raw DICOM Series"
                    )
                    
                    if deep_scan:
                        # Perform deep scan immediately
                        try:
                            meta.series_info = self._scan_dicom_series_headers(dicom_path)
                            if meta.series_info:
                                meta.description = f"Raw DICOM ({len(meta.series_info)} series)"
                        except Exception:
                            pass
                            
                    self.patients[patient_id] = meta
                    continue
                    
        return list(self.patients.values())

    def _scan_dicom_series_headers(self, dir_path: str) -> List[Dict]:
        """
        Scans a DICOM directory and returns a list of available series with their metadata.
        Does NOT load pixel data. Optimized for speed.
        """
        import collections
        
        files = [os.path.join(dir_path, f) for f in os.listdir(dir_path) 
                 if not f.startswith('.')]
        
        series_info = {}
        
        for f in files:
            try:
                ds = pydicom.dcmread(f, stop_before_pixels=True)
                uid = ds.SeriesInstanceUID
                
                if uid not in series_info:
                    rows = getattr(ds, 'Rows', 0)
                    cols = getattr(ds, 'Columns', 0)
                    series_info[uid] = {
                        'uid': uid,
                        'description': str(getattr(ds, 'SeriesDescription', 'Unknown')),
                        'modality': str(getattr(ds, 'Modality', 'Unknown')),
                        'instances': 0,
                        'size': f"{rows}x{cols}",
                        'files': []
                    }
                series_info[uid]['instances'] += 1
                series_info[uid]['files'].append(f)
            except Exception:
                continue
                
        return list(series_info.values())

    def load_volume(self, metadata: PatientMetadata, series_uid: Optional[str] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Loads the volume data for a specific patient.
        Returns: (volume_array, affine_matrix)
        """
        if metadata.data_type == "NIFTI":
            return self._load_nifti(metadata.path)
        elif metadata.data_type == "DICOM":
            return self._load_dicom_series(metadata.path, series_uid)
        else:
            raise ValueError(f"Unknown data type: {metadata.data_type}")

    def _load_nifti(self, file_path: str) -> Tuple[np.ndarray, np.ndarray]:
        # Use nibabel to load NIfTI
        # For gzipped files, sometimes we get distance code errors if file is corrupted or weirdly compressed.
        # Try reading as standard first.
        try:
            img = nib.load(file_path)
            # Force read data to catch decompression errors immediately
            data = img.get_fdata().astype(np.float32)
        except Exception as e:
            # If generic load fails, it might be a gzip issue. 
            # Sometimes users rename .nii to .nii.gz or vice versa incorrectly.
            # Or the file is truly corrupt.
            raise ValueError(f"Failed to read NIfTI file {os.path.basename(file_path)}. It might be corrupted. details: {e}")

        # Nibabel loads as (X, Y, Z), we might want to standardize orientation
        return data, img.affine

    def _load_dicom_series(self, dir_path: str, target_uid: Optional[str] = None) -> Tuple[np.ndarray, np.ndarray]:
        import collections
        
        # List all files
        files = [os.path.join(dir_path, f) for f in os.listdir(dir_path) 
                 if not f.startswith('.')] # Ignore hidden files
        
        # First pass: Group by SeriesInstanceUID without loading pixels
        series_files = collections.defaultdict(list)
        series_info = {}
        
        # Tags we want to inspect quickly
        # 0020|000e SeriesInstanceUID
        # 0008|103e SeriesDescription
        # 0008|0060 Modality
        
        for f in files:
            try:
                # stop_before_pixels=True is CRITICAL for speed on large datasets (16k files)
                ds = pydicom.dcmread(f, stop_before_pixels=True)
                uid = ds.SeriesInstanceUID
                
                # Optimization: If we have a target, we could skip others, BUT
                # we need to build series_files[uid] fully. 
                # If we only process matching UIDs, we save time.
                if target_uid and uid != target_uid:
                    continue

                series_files[uid].append(f)
                
                if uid not in series_info:
                    series_info[uid] = {
                        'desc': str(getattr(ds, 'SeriesDescription', '')),
                        'modality': str(getattr(ds, 'Modality', '')),
                        'slices': 0
                    }
                series_info[uid]['slices'] += 1
            except Exception:
                continue 
                
        if not series_files:
            # If filtering by UID, maybe we found nothing matching
            if target_uid:
                 raise ValueError(f"Series UID {target_uid} not found or no valid files.")
            raise ValueError("No valid DICOM files found in directory.")
            
        # Select the series to load
        if target_uid:
            best_uid = target_uid
        else:
            # Select the "best" series to display (Old heuristic logic)
            best_uid = None
            best_score = -1
            
            for uid, info in series_info.items():
                count = info['slices']
                desc = info['desc'].upper()
                modality = info['modality'].upper()
                
                score = 0
                
                # Prefer MR
                if modality == 'MR':
                    score += 10
                    
                # Prefer Typical Anatomical Volume counts (e.g., 50-600 slices)
                # Localizers usually have < 20. fMRI/DTI usually have > 1000 (if flat) or exactly 1 volume count.
                if 50 <= count <= 600:
                    score += 50
                elif count > 600:
                     # If it's huge, it's likely a time-series. 
                     # Unless it's high-res. But usually we prefer the T1.
                     score -= 20 
                
                # Prefer T1/T2 keywords
                if 'T1' in desc or 'MPRAGE' in desc or 'SPGR' in desc or 'BRAVO' in desc:
                    score += 100
                elif 'T2' in desc:
                    score += 80
                    
                if score > best_score:
                    best_score = score
                    best_uid = uid
                    
            if not best_uid:
                # Fallback to series with most slices if no heuristics match
                best_uid = max(series_info, key=lambda k: series_info[k]['slices'])
            
        # Now fully load ONLY the selected series
        selected_files = series_files[best_uid]
        slices = []
        for f in selected_files:
            try:
                ds = pydicom.dcmread(f) # Load full data now
                slices.append(ds)
            except Exception:
                continue
                
        # Now fully load ONLY the selected series
        selected_files = series_files[best_uid]
        slices = []
        for f in selected_files:
            try:
                ds = pydicom.dcmread(f) # Load full data now
                slices.append(ds)
            except Exception:
                continue
                
        # Sort by Instance Number or Image Position
        # We need to determine the main orientation (Axial, Sagittal, Coronal)
        # To sort correctly along the acquisition axis.
        
        sort_axis = 2 # Default to Z (Axial)
        
        if slices and hasattr(slices[0], 'ImageOrientationPatient'):
            iop = slices[0].ImageOrientationPatient
            # Standard DICOM: IOP = [Xx, Xy, Xz, Yx, Yy, Yz]
            # Normal = X cross Y
            row_cos = np.array(iop[:3])
            col_cos = np.array(iop[3:])
            normal = np.cross(row_cos, col_cos)
            
            # Find which axis (x,y,z) has the largest component in normal
            abs_normal = np.abs(normal)
            sort_axis = np.argmax(abs_normal) # 0=X, 1=Y, 2=Z
        
        # Check if ImagePositionPatient exists
        try:
            slices.sort(key=lambda x: float(x.ImagePositionPatient[sort_axis]))
            
            # --- NEW LOGIC FOR 4D DATASETS (fMRI / DTI) ---
            # Check if we have duplicate positions along the sort axis.
            # If so, it means we have multiple timepoints/directions for the same slice.
            # We should group them and take only one volume (e.g., the first timepoint) for 3D viz.
            
            positions = [float(x.ImagePositionPatient[sort_axis]) for x in slices]
            
            # Use rounding to handle floating point jitter (e.g. 0.000001 diff)
            # Rounding to 3 decimals = 1 micron precision, should be safe enough.
            rounded_positions = [round(p, 3) for p in positions]
            unique_positions = sorted(list(set(rounded_positions)))
            
            if len(unique_positions) < len(slices):
                print(f"Detected 4D dataset. Raw slices: {len(slices)}. Unique Z-positions: {len(unique_positions)}.")
                
                # Map position -> slice
                seen_positions = set()
                unique_slices = []
                
                # We iterate through the SORTED slices.
                # Because we sorted by raw float position, the duplicates are adjacent.
                # We take the first one of each 'group' (which corresponds to rounded position).
                
                for i, s in enumerate(slices):
                    pos = rounded_positions[i]
                    if pos not in seen_positions:
                        seen_positions.add(pos)
                        unique_slices.append(s)
                
                # Replace slices with the filtered structural volume
                slices = unique_slices
                print(f"Reduced to {len(slices)} slices for visualization.")

        except AttributeError:
            try:
                slices.sort(key=lambda x: int(x.InstanceNumber))
            except AttributeError:
                slices.sort(key=lambda x: x.filename)
        
        # Create 3D volume
        # Stack pixel arrays -> (N_slices, Rows, Cols)
        # Usually Rows=Y, Cols=X.
        # So we get (S, Y, X) where S is the sorting axis.
        if not slices:
             raise ValueError("No slices found after processing.")

        volume = np.stack([s.pixel_array for s in slices])
        
        # Convert to HU if RescaleSlope/Intercept exist
        if hasattr(slices[0], 'RescaleSlope') and hasattr(slices[0], 'RescaleIntercept'):
            slope = slices[0].RescaleSlope
            intercept = slices[0].RescaleIntercept
            volume = volume * slope + intercept
            
        # Permute axes to match (X, Y, Z) standard for Viewer
        # User feedback: "Z and Y are swapped". 
        # Current logic for Axial: Transpose (2, 1, 0) -> (X, Y, Z) assuming input was (Z, Y, X).
        # If user sees Y where Z should be, and Z where Y should be, we likely have (X, Z, Y).
        # Let's adjust based on observation of standard Axial DICOMs.
         
        if sort_axis == 0: # Sagittal
            # Input (X, Y, Z) roughly.
            # Slices are X. Pixels usually (Y, Z). -> (X, Y, Z) or (X, Z, Y).
            # Based on IOP, usually (X, -Z, Y) or similar.
            # Transpose to (X, Y, Z).
            # If input is (X, Z, Y) -> (0, 2, 1).
            volume = np.transpose(volume, (0, 2, 1))
        elif sort_axis == 1: # Coronal
            # Input (Y, X, Z) roughly.
            # We want (X, Y, Z).
            # Input indices: 1=X, 0=Y, 2=Z.
            # Transpose (1, 0, 2).
            volume = np.transpose(volume, (1, 0, 2))
        else: # Axial
            # Input is (Z, Y, X).
            # We want (X, Y, Z).
            # So indices: 2 (X), 1 (Y), 0 (Z). -> (2, 1, 0).
            volume = np.transpose(volume, (2, 1, 0))

        # User feedback: "invert each 180 degrees".
        # Flipping all axes rotates all orthogonal views by 180 degrees.
        # volume = np.flip(volume, (0, 1, 2))

        # NEW FEEDBACK: "X and Y are inversed/upside down, I need them rotated 180 degrees".
        # But "invert 180" is ambiguous. Usually it means flipping both axes.
        # If the previous flip(0, 1, 2) was wrong, let's check.
        # Standard DICOM usually loads Upside Down if we just read pixels blindly because
        # DICOM origin is Top-Left, but plotting libraries often assume Bottom-Left or vice versa.
        
        # If the user specifically says "X and Y are inverted", we probably need to flip X and Y.
        # volume = np.flip(volume, (0, 1)) # Flip X and Y
        
        # Let's try reverting to NO flips first, or specific flips.
        # If the user says "turn 180 degrees", they usually mean a rotation in the plane (X-Y).
        # Rotating 180 is equivalent to flipping both X and Y.
        # The previous code flipped (0, 1, 2). Maybe the Z flip was wrong?
        
        # Let's apply a 180 rotation on the X-Y plane (Axial).
        # In our volume (X, Y, Z), X and Y are axes 0 and 1.
        volume = np.rot90(volume, k=2, axes=(0, 1))
        
        # NOTE: If they are still mirrored, we might need a single flip on X or Y.
        # But "180 degrees" implies rotation.

        # Construct a basic affine matrix
        pixel_spacing = slices[0].PixelSpacing # [row, col] -> [Y, X] usually
        
        # Calculate true slice spacing from positions
        if len(slices) > 1 and hasattr(slices[0], 'ImagePositionPatient'):
             p1 = np.array(slices[0].ImagePositionPatient)
             p2 = np.array(slices[1].ImagePositionPatient)
             diff = p2 - p1
             real_spacing = np.sqrt(np.sum(diff**2))
             
             # Sanity check for 4D or weird spacing
             if real_spacing == 0:
                 real_spacing = getattr(slices[0], 'SliceThickness', 1.0)
        else:
             real_spacing = getattr(slices[0], 'SliceThickness', 1.0)
        
        # FIX: Ensure pixel spacing values are floats, not strings
        if isinstance(pixel_spacing[0], str) or isinstance(pixel_spacing[0], pydicom.valuerep.DSfloat):
             pixel_spacing = [float(x) for x in pixel_spacing]
             
        # Update affine to reflect the new axis order (X, Y, Z) for Axial
        affine = np.eye(4)
        if sort_axis == 2: # Axial: now (X, Y, Z)
            # Originally PixelSpacing was [Y, X]. SliceThickness was Z.
            # New dims: 0:X, 1:Y, 2:Z
            affine[0, 0] = pixel_spacing[1] # X
            affine[1, 1] = pixel_spacing[0] # Y
            affine[2, 2] = real_spacing     # Z
        elif sort_axis == 0: # Sagittal: now (X, Z, Y)
             # Originally PixelSpacing [Rows~Y, Cols~Z]. SliceThickness X.
             # New dims: 0:X, 1:Z, 2:Y
             affine[0, 0] = real_spacing
             affine[1, 1] = pixel_spacing[1]
             affine[2, 2] = pixel_spacing[0]
        else:
            affine[0, 0] = pixel_spacing[1]
            affine[1, 1] = pixel_spacing[0]
            affine[2, 2] = real_spacing
        
        # FIX: Handle large spacing discrepancies (Anisotropy)
        # If Z spacing is much larger than X/Y (e.g. 6mm vs 0.5mm), 
        # the volume looks squashed or pixelated in 3D unless handled.
        # We return the affine, but the Viewer needs to respect it.
        # Some sequences like FLAIR/DTI might have huge slice gaps.
        
        return volume.astype(np.float32), affine

