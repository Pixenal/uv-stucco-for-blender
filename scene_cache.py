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
	return Query(False, size = size, desc = desc)

def sceneImport(shmCtx: ctypes.c_void_p) -> None:
	relevant: list[bpy.types.Object] = []
	i = 0
	while True:
		query = importQuery(shmCtx, stuc.ShmDesc.OBJ)
		if query.close:
			break
		nameUtf8 = (ctypes.c_byte * query.size.value)()
		err = stucLib.stucBlenderSceneImportStr(shmCtx, nameUtf8)
		if err != 1:
			raise Exception()
		name = ctypes.cast(nameUtf8, ctypes.c_char_p).value.decode('utf-8')#type:ignore
		print(f"importing target {name}, idx is {i}")
		query = importQuery(shmCtx, stuc.ShmDesc.CRC)
		if query.close:
			break
		crc = ctypes.c_uint64()
		err = stucLib.stucBlenderSceneImportCrc(shmCtx, ctypes.pointer(crc))
		if err != 1:
			raise Exception()
		query = importQuery(shmCtx, stuc.ShmDesc.BOOL)
		if query.close:
			break
		crcOnly = ctypes.c_bool()
		err = stucLib.stucBlenderSceneImportBool(shmCtx, ctypes.pointer(crcOnly))
		if err != 1:
			raise Exception()
		print(f"import - crcOnly is {crcOnly.value}")
		stucObj = stuc.StucObject()
		query = importQuery(shmCtx, stuc.ShmDesc.XFORM)
		if query.close:
			break
		err = stucLib.stucBlenderSceneImportXform(
			shmCtx,
			ctypes.pointer(stucObj.transform)
		)
		if err != 1:
			raise Exception()
		if crcOnly.value:
			upToDate = crcCmpWithCache(name, crc)
			print(f"import - upToDate is {upToDate}")
			if upToDate:
				obj = bpy.data.objects.get(f"{name}.Stuc", None)
				if not obj:
					raise Exception()
				utils.setBlenderMatrix(obj.matrix_world, stucObj.transform)
				relevant.append(obj)
			err = stucLib.stucBlenderSceneExportBool(
				shmCtx,
				stuc.ShmDesc.BOOL.value,
				ctypes.c_bool(upToDate)
			)
			if err != 1:
				raise Exception()
			i += 1
			continue

		query = importQuery(shmCtx, stuc.ShmDesc.UV_SCALE)
		if query.close:
			break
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
			break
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
		obj = mapping.addOrUpdateBlendMesh(
			bpy.context,
			stucObj,
			idxAttribs,
			name,
			crc,
			uvScale
		)
		relevant.append(obj)
		i += 1
	stucCol = mapping.getStucCol(bpy.context)
	for obj in stucCol.objects:
		if obj not in relevant:
			bpy.data.objects.remove(obj)

def sceneImportToFile(shmName: str, shmServer: str) -> None:
	try:
		shmCtx = sceneImportInit(shmName)
		shmCtxPtr = ctypes.cast(ctypes.pointer(shmCtx), ctypes.c_void_p)
		sceneImport(shmCtxPtr)
		sceneImportDestroy(shmCtxPtr)
		bpy.ops.wm.save_mainfile(filepath = client.createCachePath(shmServer))
	except Exception as e:
		print(e)
		pass
	bpy.ops.wm.quit_blender()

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
	checkIfVisible: bool = True
) -> bpy.types.Object | None:
	obj = col.objects.get(target.obj.name + ".Stuc", None)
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
		