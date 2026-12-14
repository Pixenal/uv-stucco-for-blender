'''
SPDX-FileCopyrightText: 2025 Caleb Dawson
SPDX-License-Identifier: GPL-3.0-only
'''

from hmac import new
import sys
import ctypes
import re
from enum import Enum
import os
import pdb
import shutil

import bpy

from . import c_lib
stucLib = c_lib.stucLib
from . import stuc
from . import mapping
from . import client
from . import props
from . import utils

stucCacheExportDir: str = ""
stucCacheRelevant: list[bpy.types.Object] = []
stucCacheUpdated: list[bpy.types.Object] = []

def sceneImportInit(shmName: str) -> stuc.PixioShmCtx:
	shmCtx = stuc.PixioShmCtx()
	err = stucLib.stucBlenderSceneImportInit(
		ctypes.pointer(shmCtx),
		shmName.encode('utf-8')
	)
	if err != 1:
		raise Exception()
	return shmCtx

def sceneImportDestroy(shmCtx: ctypes.c_void_p) -> None:
	err = stucLib.stucBlenderSceneImportDestroy(shmCtx)
	if err != 1:
		raise Exception()
	shmCtx = ctypes.c_void_p()

def crcCmpWithCache(name: str, crc: ctypes.c_uint64) -> bool:
	obj = bpy.data.objects.get(f"{name}.Stuc", None)
	if not obj:
		return False
	return int(obj.stucCrc) == crc.value#type:ignore

class Query():
	def __init__(
			self,
			close: bool,
			size: ctypes.c_int32 = ctypes.c_int32(),
			desc: ctypes.c_int32 = ctypes.c_int32()
		) -> None:
		self.close = close
		self.size = size
		self.desc = desc

def importQuery(shmCtx: ctypes.c_void_p, expectDesc: stuc.ShmDesc) -> Query:
	size = ctypes.c_int32()
	desc = ctypes.c_int32()
	close = ctypes.c_bool()
	err = stucLib.stucBlenderSceneImportQuery(
		shmCtx,
		ctypes.pointer(size),
		ctypes.pointer(desc),
		ctypes.pointer(close)
	)
	if err != 1:
		raise Exception()
	if close.value:
		return Query(True)
	if desc.value != expectDesc.value:
		raise Exception()
	if not size and expectDesc != stuc.ShmDesc.CHECK:
		raise Exception(f"size should only be 0 when desc is CHECK, desc was {expectDesc}")
	return Query(False, size = size, desc = desc)

def exportDoneStatus(shmCtx: ctypes.c_void_p, status: bool) -> None:
	err = stucLib.stucBlenderSceneExportBool(
		shmCtx,
		stuc.ShmDesc.DONE.value,
		status
	)
	if err != 1:
		raise Exception()

def runScript(shmCtx: ctypes.c_void_p) -> bool:
	query = importQuery(shmCtx, stuc.ShmDesc.SCRIPT)
	if query.close:
		return True
	scriptUtf8 = (ctypes.c_byte * (query.size.value + 1))()
	err = stucLib.stucBlenderSceneImportStr(shmCtx, scriptUtf8)
	if err != 1:
		raise Exception()
	scriptUtf8 = ctypes.cast(scriptUtf8, ctypes.c_char_p).value
	script = scriptUtf8.decode('utf-8')#type:ignore
	print("running cache script")
	try:
		exec(script)#type:ignore
	except Exception as e:
		print("error running script")
		print(e)
	query = importQuery(shmCtx, stuc.ShmDesc.CHECK)
	return query.close

def exportUpdated(shmCtx: ctypes.c_void_p) -> bool:
	query = importQuery(shmCtx, stuc.ShmDesc.DIR)
	if query.close:
		return True
	dirUtf8 = (ctypes.c_byte * (query.size.value + 1))()
	err = stucLib.stucBlenderSceneImportStr(shmCtx, dirUtf8)
	if err != 1:
		raise Exception()
	dir = ctypes.cast(dirUtf8, ctypes.c_char_p).value.decode('utf-8')#type:ignore
	global stucCacheExportDir
	stucCacheExportDir = dir
	bpy.ops.object.select_all(action = 'DESELECT')
	objCount = len(stucCacheUpdated)
	if not len(stucCacheUpdated):
		query = importQuery(shmCtx, stuc.ShmDesc.CHECK)
		if query.close:
			return True
		exportDoneStatus(shmCtx, True)
		return False
	for idx, obj in enumerate(stucCacheUpdated):
		obj.select_set(True)
		mod = obj.modifiers.new(name = "TEMPStucExportTris", type = 'TRIANGULATE')
		try:
			if not mod:
				raise Exception("failed to add triangulate modifier")
			mod.quad_method = 'BEAUTY'#type:ignore
			mod.ngon_method = 'BEAUTY'#type:ignore
			mod.keep_custom_normals = True#type:ignore
			bpy.ops.export_scene.fbx(
				filepath = f"{dir}/{obj.name}.fbx",
				check_existing = False,
				use_selection = True,
				apply_scale_options = "FBX_SCALE_NONE",
				use_mesh_modifiers_render = False,
				mesh_smooth_type = 'FACE',
				bake_anim = False
			)
		except Exception as e:
			print(f"failed to export {obj.name}, skipping")
			print(e)
		obj.modifiers.remove(mod)
		obj.select_set(False)

		#receive check so server knows we haven't hung
		query = importQuery(shmCtx, stuc.ShmDesc.CHECK)
		if query.close:
			return True
		exportDoneStatus(shmCtx, idx == objCount - 1)#let server know we're done
	return False

def importObj(shmCtx: ctypes.c_void_p, objIdx: int, isNew: list[bool]) -> bool:
	query = importQuery(shmCtx, stuc.ShmDesc.NAME)
	if query.close:
		return True
	nameUtf8 = (ctypes.c_byte * (query.size.value + 1))()
	err = stucLib.stucBlenderSceneImportStr(shmCtx, nameUtf8)
	if err != 1:
		raise Exception()
	name = ctypes.cast(nameUtf8, ctypes.c_char_p).value.decode('utf-8')#type:ignore
	print(f"importing target {name}, idx is {objIdx}")
	query = importQuery(shmCtx, stuc.ShmDesc.CRC)
	if query.close:
		return True
	crc = ctypes.c_uint64()
	err = stucLib.stucBlenderSceneImportCrc(shmCtx, ctypes.pointer(crc))
	if err != 1:
		raise Exception()
	query = importQuery(shmCtx, stuc.ShmDesc.BOOL)
	if query.close:
		return True
	crcOnly = ctypes.c_bool()
	err = stucLib.stucBlenderSceneImportBool(shmCtx, ctypes.pointer(crcOnly))
	if err != 1:
		raise Exception()
	#print(f"import - crcOnly is {crcOnly.value}")
	stucObj = stuc.StucObject()
	query = importQuery(shmCtx, stuc.ShmDesc.XFORM)
	if query.close:
		return True
	err = stucLib.stucBlenderSceneImportXform(
		shmCtx,
		ctypes.pointer(stucObj.transform)
	)
	if err != 1:
		raise Exception()
	global stucCacheRelevant
	if crcOnly.value:
		upToDate = crcCmpWithCache(name, crc)
		#print(f"import - upToDate is {upToDate}")
		if upToDate:
			objName = f"{name}.Stuc"
			obj = bpy.data.objects.get(objName, None)
			if not obj:
				raise Exception()
			partCount = obj.get("stucPartCount", None)
			part = 0
			while part < partCount:
				partName = f"{objName}.Part{part}" if part else objName
				partObj = bpy.data.objects.get(partName, None)
				if partObj:
					utils.setBlenderMatrix(partObj.matrix_world, stucObj.transform)
					stucCacheRelevant.append(partObj)
				part += 1
		err = stucLib.stucBlenderSceneExportBool(
			shmCtx,
			stuc.ShmDesc.BOOL.value,
			ctypes.c_bool(upToDate)
		)
		if err != 1:
			raise Exception()
		return False

	query = importQuery(shmCtx, stuc.ShmDesc.UV_SCALE)
	if query.close:
		return True
	uvScale = stuc.StucVec2(1.0, 1.0)
	err = stucLib.stucBlenderSceneImportV2F32(shmCtx, ctypes.pointer(uvScale))
	if err != 1:
		raise Exception()
	
	stucMesh = stuc.StucMesh()
	stucObj.pData = ctypes.cast(
		ctypes.cast(ctypes.pointer(stucMesh), ctypes.c_void_p),
		ctypes.POINTER(stuc.StucObjectData)
	)
	query = importQuery(shmCtx, stuc.ShmDesc.MESH)
	if query.close:
		return True
	err = stucLib.stucBlenderSceneImportMesh(shmCtx, ctypes.pointer(stucMesh))
	if err != 1:
		raise Exception()
	query = importQuery(shmCtx, stuc.ShmDesc.IDX_ATTRIB_ARR)
	if query.close:
		raise Exception()
	idxAttribs = stuc.StucAttribIndexedArr()
	err = stucLib.stucBlenderSceneImportIdxAttribs(
		shmCtx,
		ctypes.pointer(idxAttribs)
	)
	if err != 1:
		raise Exception()
	
	query = importQuery(shmCtx, stuc.ShmDesc.PART)
	if query.close:
		return True
	part = ctypes.c_int32()
	err = stucLib.stucBlenderSceneImportI32(shmCtx, ctypes.pointer(part))
	if err != 1:
		raise Exception()
	obj = mapping.addOrUpdateBlendMesh(
		bpy.context,
		part.value,
		stucObj,
		idxAttribs,
		name,
		crc,
		uvScale,
		isNew
	)
	if not part.value:
		query = importQuery(shmCtx, stuc.ShmDesc.PART_COUNT)
		if query.close:
			return True
		partCount = ctypes.c_int32()
		err = stucLib.stucBlenderSceneImportI32(shmCtx, ctypes.pointer(partCount))
		if err != 1:
			raise Exception()
		obj["stucPartCount"] = partCount.value
	global stucCacheUpdated
	stucCacheUpdated.append(obj)
	stucCacheRelevant.append(obj)
	return False

def sceneImport(shmCtx: ctypes.c_void_p) -> None:
	global stucCacheExportDir
	stucCacheExportDir = ""
	global stucCacheRelevant
	global stucCacheUpdated
	stucCacheRelevant.clear()
	stucCacheUpdated.clear()
	needsLink: list[bool] = [False]
	i = 0
	while True:
		query = importQuery(shmCtx, stuc.ShmDesc.MODE)
		if query.close:
			break
		modeUtf8 = (ctypes.c_byte * (query.size.value + 1))()
		err = stucLib.stucBlenderSceneImportStr(shmCtx, modeUtf8)
		if err != 1:
			raise Exception()
		mode = ctypes.cast(modeUtf8, ctypes.c_char_p).value
		#print(f"mode is {mode}")
		mode = mode.decode('utf-8')#type:ignore
		match mode:
			case "wait":
				pass
			case "clean":
				stucCol = mapping.getStucCol(bpy.context)
				for obj in stucCol.objects:
					if ".Stuc" in obj.name and obj not in stucCacheRelevant:
						needsLink[0] = True
						bpy.data.objects.remove(obj)
			case "script":
				close = runScript(shmCtx)
			case "export":
				close = exportUpdated(shmCtx)
			case "obj":
				close = importObj(shmCtx, i, needsLink)
				i += 1
			case "needsLink":
				err = stucLib.stucBlenderSceneExportBool(
					shmCtx,
					stuc.ShmDesc.BOOL.value,
					ctypes.c_bool(needsLink[0])
				)
				if err != 1:
					raise Exception()
			case _:
				raise Exception("invalid mode string")
		if close:
			break

def sceneImportToFile(shmName: str, shmServer: str) -> None:
	try:
		cachePath = client.createCachePath(shmServer)
		if not bpy.data.is_saved:
			#save so user script can use blend-file dir & rel paths if needed
			bpy.ops.wm.save_mainfile(filepath = cachePath)
		shmCtx = sceneImportInit(shmName)
		shmCtxPtr = ctypes.cast(ctypes.pointer(shmCtx), ctypes.c_void_p)
		sceneImport(shmCtxPtr)
		sceneImportDestroy(shmCtxPtr)
		bpy.ops.wm.save_mainfile(filepath = cachePath)
	except Exception as e:
		print(e)
	bpy.ops.wm.quit_blender()

def cacheObjUnlink(stucCol: bpy.types.Collection, obj: bpy.types.Object) -> None:
	stucCol.objects.unlink(obj)
	name = obj.name
	while True:#linked objects seem to double up in bpy.data, so loop removal
		dataObj = bpy.data.objects.get(name, None)
		if not dataObj:
			break
		print(f"removing obj {name}")
		bpy.data.objects.remove(dataObj)

def linkCache(context: bpy.types.Context, filepath: str) -> None:
	cachePath = bpy.path.relpath(client.createCachePath(filepath))
	stucCol = bpy.data.collections.get(client.cacheFolder, None)
	#reload existing linked objects if present
	cacheLib = bpy.data.libraries.get(bpy.path.basename(cachePath), None)
	if cacheLib:
		cacheLib.reload()
	#now link in any new objects from cache
	cacheLib = bpy.data.libraries.load(
		cachePath,
		link = True,
		create_liboverrides = True
	)
	with cacheLib as (dataSrc, dataDest):
		if stucCol:
			for obj in stucCol.objects:
				if obj.name not in dataSrc.objects:
					cacheObjUnlink(stucCol, obj)
		dataDest.objects = [
			name for name in dataSrc.objects if
			".Stuc" in name and (not stucCol or not name in stucCol.objects)
		]
	if not stucCol:
		stucCol = bpy.data.collections.new(name = client.cacheFolder)
	if not context.scene.collection.children.get(stucCol.name, None):
		context.scene.collection.children.link(stucCol)
	for obj in dataDest.objects:
		stucCol.objects.link(obj)

def getCacheIfVisible(context: bpy.types.Context) -> bpy.types.Collection | None:
	stucLayCol = context.view_layer.layer_collection.children.get(client.cacheFolder, None)
	if not stucLayCol or not stucLayCol.is_visible:
		return None
	stucCol = bpy.data.collections.get(client.cacheFolder, None)
	if not stucCol or stucCol.hide_viewport or not context.scene.user_of_id(stucCol): #type:ignore
		return None
	return stucCol

def getTargetInCache(
	col: bpy.types.Collection,
	target: props.StucTarget,
	checkIfVisible: bool = True,
	part: int = 0
) -> bpy.types.Object | None:
	name = f"{target.obj.name}.Stuc" + (f".Part{part}" if part else "")
	obj = col.objects.get(name, None)
	if obj and (not obj.hide_viewport and not obj.hide_get() or not checkIfVisible):
		return obj
	return None

def correctCacheLib() -> None:
	filename = bpy.path.display_name_from_filepath(bpy.data.filepath)
	for lib in bpy.data.libraries:
		#'in' rather than '==' to cache .blend1
		if f"{client.cacheFolder}_{filename}.blend" in lib.name:
			if lib.name[-1] == '1':
				#this shouldn't happen
				print("STUC WARNING: linked cache is .blend1 not .blend???")
			newPath = os.path.abspath(client.createCachePath(bpy.data.filepath))
			oldPath = os.path.abspath(lib.filepath)
			if newPath == oldPath:
				return
			if not os.path.exists(newPath) and os.path.exists(oldPath):
				shutil.copyfile(oldPath, newPath)
			lib.name = bpy.path.basename(newPath)
			lib.filepath = newPath
		