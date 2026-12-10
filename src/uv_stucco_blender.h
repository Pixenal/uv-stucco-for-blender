/* 
SPDX-FileCopyrightText: 2025 Caleb Dawson
SPDX-License-Identifier: GPL-3.0-only
*/

#pragma once


//#define STUC_DEBUG_UTILS
#include <uv_stucco.h>

#ifdef WIN32 
	#define STUC_BLENDER_EXPORT __declspec(dllexport)
#else
	#define STUC_BLENDER_EXPORT __attribute__((visibility("default")))
#endif

typedef enum TargetCacheType {
	MESH_CACHE_NONE,
	MESH_CACHE_IN,
	MESH_CACHE_IN_EDIT,
	MESH_CACHE_OUT
} TargetCacheType;

typedef enum DepStatus {
	DEP_STATUS_NONE,
	DEP_STATUS_DIRTY_MAP,
	DEP_STATUS_DIRTY_DEP,
	DEP_STATUS_CLEAN,
	DEP_STATUS_FILE_NOT_FOUND,
} DepStatus;

//TODO this isn't really a library header, so we don't need to prefix types like this
typedef struct StucBlenderMatTable{
	int8_t *pArr;
	int32_t count;
} StucBlenderMatTable;

typedef struct StucBlenderMatTableArr{
	StucBlenderMatTable *pArr;
	int32_t count;
} StucBlenderMatTableArr;

typedef struct StrWithLen {
	char *pStr;
	int32_t len;
} StrWithLen;

typedef int8_t I8;

STUC_BLENDER_EXPORT
PixErr stucBlenderInit(const char *pLogPath);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportInit(
	StucMapExport *pHandle,
	const char *pPath,
	bool compress
);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportEnd(StucMapExport *pHandle);
STUC_BLENDER_EXPORT
void stucBlenderMapExportDestroy(StucMapExport *pHandle);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportTargetAdd(
	void *pHandle,
	StucMapArr *pMapArr,
	const StucObject *pObj,
	const StucAttribIndexedArr *pIndexedAttribs
);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportObjAdd(
	void *pHandle,
	const StucObject *pObj,
	const StucAttribIndexedArr *pIndexedAttribs
);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportUsgAdd(void *pHandle, StucUsg *pUsg);
STUC_BLENDER_EXPORT
StucErr stucBlenderMapExportUsgCutoffAdd(void *pHandle, StucObject *pFlatCutoff);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapLoadForEdit(
	const char *pFilepath,
	int32_t *pObjCount,
	StucObject **ppObjArr,
	int32_t *pUsgCount,
	StucUsg **ppUsgArr,
	int32_t *pFlatCutoffCount,
	StucObject **ppFlatCutoffArr,
	StucAttribIndexedArr *pIndexedAttribs
);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapLoad(
	const char *pName,
	PixtyStrArr *pDepDirs,
	int32_t (* fpGetMapPath)(
		const char *,
		const char *,
		const PixtyStrArr *,
		char *,
		double *
	),
	void (* fpStoreMap)(
		const char *,
		const char *,
		double,
		StucMapStatus,
		const StucMapDepPtrArr *
	)
);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapMeshGet(
	const char *pMap,
	const StucMesh **ppMesh,
	StucAttribIndexedArr **ppIdxAttribs,
	bool forRender
);
STUC_BLENDER_EXPORT
PixErr stucBlenderMeshPrepForRender(StucMesh *pMesh, bool triangulate, bool splitAll);
STUC_BLENDER_EXPORT
PixErr stucBlenderMeshCpy(StucMesh *pDest, const StucMesh *pSrc);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapMeshRenderUpdate(const char *pMap);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapUnload(const char *pName);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapToMesh(
	PixthJob *pJobHandle,
	StucMapArr *pMapArr,
	StucMesh *pMesh,
	StucAttribIndexedArr *pInIndexedAttribs,
	StucOutArr *pOutArr,
	PixtyV2_F32 *pUvScaleOut,
	int32_t *pPushedJobs,
	bool triangulate,
	bool splitParts
);
STUC_BLENDER_EXPORT
PixErr stucBlenderQueryCommonAttribs(
	const StucMesh *pMesh,
	const struct StucMap *pMap,
	StucBlendOptArr *pBlendOptArr
);
/*
STUC_BLENDER_EXPORT
PixErr stucBlenderDestroyBlendOptArr(StucBlendOptArr *pBlendOptArr);
*/
STUC_BLENDER_EXPORT
void stucBlenderCopyMeshCore(StucMesh *pDest, StucMesh *pSrc);
STUC_BLENDER_EXPORT
PixErr stucBlenderCopyMeshAttribs(StucMesh *pDest, StucMesh *pSrc);
STUC_BLENDER_EXPORT
PixErr stucBlenderObjArrDestroy(StucObjArr *pObjArr);
STUC_BLENDER_EXPORT
PixErr stucBlenderUsgArrDestroy(int32_t count, StucUsg *pUsgArr);
STUC_BLENDER_EXPORT
PixErr stucBlenderMeshDestroy(StucMesh *pMesh);
STUC_BLENDER_EXPORT
PixErr stucBlenderWaitForJobs(
	int32_t count,
	PixthJob *pJobsHandles,
	bool wait,
	bool *pDone
);
STUC_BLENDER_EXPORT
PixErr stucBlenderDestroy();
STUC_BLENDER_EXPORT
void stucBlenderCallFree(void *pData);
STUC_BLENDER_EXPORT
void *stucBlenderMapHandleGet(const char *pName);
STUC_BLENDER_EXPORT
PixErr stucBlenderAttribGet(
	StucMesh *pMesh,
	const char *pName,
	StucAttrib **ppAttrib,
	int32_t *pIdx,
	StucDomain *pDomain
);
STUC_BLENDER_EXPORT
PixErr stucBlenderTargetCacheRemove(int32_t id);
STUC_BLENDER_EXPORT
PixErr stucBlenderTargetCacheAdd(
	int32_t id,
	double timestamp,
	StucMesh *pMesh,
	StucAttribIndexedArr *pIdxAttribs,
	TargetCacheType type,
	uint64_t crc
);
STUC_BLENDER_EXPORT
PixErr stucBlenderCrcFromTarget(
	const StucMesh *pMesh,
	const StucAttribIndexedArr *pIdxAttribArr,
	const StucMapArr *pMapArr,
	StucWMode wMode,
	float wScale,
	float receiveLen,
	bool scaleMapUv,
	bool splitParts,
	uint64_t *pCrc
);
STUC_BLENDER_EXPORT
PixErr stucBlenderTargetCrc(int32_t id, TargetCacheType type, uint64_t *pCrc);
STUC_BLENDER_EXPORT
PixErr stucBlenderTargetCacheGet(
	int32_t id,
	double *pTimestamp,
	StucMesh **ppMesh,
	StucAttribIndexedArr **ppIdxAttribs,
	TargetCacheType *pType
);
STUC_BLENDER_EXPORT
PixErr stucBlenderTargetCacheClear(int32_t id, TargetCacheType type);
STUC_BLENDER_EXPORT
PixErr stucBlenderCornersForMat(StucMesh *pMesh, I32 mat, PixtyI32Arr *pCorners);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapNameGet(struct StucMap *pMap, const char **ppName);
STUC_BLENDER_EXPORT
PixErr stucBlenderEditOverlayColVert(
	I32 vertCount,
	const I8 *pSelect,
	PixtyV4_F32 *pCol
);
STUC_BLENDER_EXPORT
PixErr stucBlenderEditOverlayColEdge(
	I32 edgeCount,
	const PixtyV2_I32 *pEdges,
	PixtyV2_I32 *pEdgesSplit,
	const I8 *pSelect,
	const I8 *pPreserve,
	I32 vertCount,
	const PixtyV3_F32 *pPos,
	PixtyV3_F32 *pPosSplit,
	PixtyV4_F32 *pCol
);
STUC_BLENDER_EXPORT
PixErr stucBlenderMeshCastSel(
	const StucMesh *pMesh,
	float *pSelCorners,
	const int8_t *pSelFaces
);
STUC_BLENDER_EXPORT
void stucBlenderArrayCast(
	void *pDest, int32_t sizeDest,
	void *pSrc, int32_t sizeSrc,
	int32_t len
);
STUC_BLENDER_EXPORT
StucErr stucBlenderAttribArrGet(
	StucMesh *pMesh,
	StucDomain domain,
	StucAttribArray **ppArr
);

typedef enum ShmDesc {
	STUCB_SHM_NONE,
	STUCB_SHM_DIR,
	STUCB_SHM_NAME,
	STUCB_SHM_CRC,
	STUCB_SHM_OBJ,
	STUCB_SHM_XFORM,
	STUCB_SHM_MESH,
	STUCB_SHM_FACES,
	STUCB_SHM_CORNERS,
	STUCB_SHM_EDGES,
	STUCB_SHM_ATTRIB,
	STUCB_SHM_ATTRIB_DATA,
	STUCB_SHM_IDX_ATTRIB_ARR,
	STUCB_SHM_IDX_ATTRIB,
	STUCB_SHM_IDX_ATTRIB_DATA,
	STUCB_SHM_BOOL,
	STUCB_SHM_UV_SCALE,
	STUCB_SHM_MODE,
	STUCB_SHM_CHECK,
	STUCB_SHM_DONE,
	STUCB_SHM_SCRIPT,
	STUCB_SHM_PART,
	STUCB_SHM_PART_COUNT
} ShmDesc;

STUC_BLENDER_EXPORT
I32 stucBlenderShmNameMaxLen();
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportInit(PixioShmCtx *pShmCtx, char *pName);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportInit(PixioShmCtx *pShmCtx, char *pName);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportStr(
	PixioShmCtx *pShmCtx,
	ShmDesc desc,
	I32 size,
	const char *pName
);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportCheck(PixioShmCtx *pShmCtx);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportCrc(PixioShmCtx *pShmCtx, U64 crc);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportBool(PixioShmCtx *pShmCtx, ShmDesc desc, bool val);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportMesh(PixioShmCtx *pShmCtx, const StucMesh *pMesh);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportObj(
	PixioShmCtx *pShmCtx,
	const char *pName,
	U64 crc,
	const StucObject *pObj,
	PixtyV2_F32 uvScaleOut
);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportIdxAttribs(
	PixioShmCtx *pShmCtx,
	const StucAttribIndexedArr *pArr
);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportPartInfo(PixioShmCtx *pShmCtx, I32 part, I32 partCount);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportV2F32(PixioShmCtx *pShmCtx, PixtyV2_F32 *pVal);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportStr(PixioShmCtx *pShmCtx, char *pStr);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportI32(PixioShmCtx *pShmCtx, I32 *pVal);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportCrc(PixioShmCtx *pShmCtx, U64 *pCrc);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportBool(PixioShmCtx *pShmCtx, bool *pVal);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportMesh(PixioShmCtx *pShmCtx, StucMesh *pMesh);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportXform(PixioShmCtx *pShmCtx, PixtyM4x4 *pXform);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportIdxAttribs(PixioShmCtx *pShmCtx, StucAttribIndexedArr *pArr);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportQuery(
	PixioShmCtx *pShmCtx,
	int32_t *pSize,
	ShmDesc *pDesc,
	bool *pClose
);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneExportDestroy(PixioShmCtx *pShmCtx);
STUC_BLENDER_EXPORT
PixErr stucBlenderSceneImportDestroy(PixioShmCtx *pShmCtx);
STUC_BLENDER_EXPORT
PixErr stucBlenderThreadPoolLogDump(const char *pPath);
STUC_BLENDER_EXPORT
PixErr stucBlenderMapZBoundsGet(const struct StucMap *pMap, PixtyV2_F32 *pZBounds);
STUC_BLENDER_EXPORT
void stucBlenderLogEnableSet(bool value);
STUC_BLENDER_EXPORT
PixErr stucBlenderVertNormalsCalc(
	const PixtyI32Arr *pFaces,
	const PixtyI32Arr *pCorners,
	const PixtyV3_F32Arr *pPos,
	PixtyV3_F32 *pNormals
);
STUC_BLENDER_EXPORT
PixErr stucBlenderOutArrDestroy(StucOutArr *pOutArr, bool deep);

//funcs for verifying c structs mirrored in python are correct size
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucVec2(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucVec3(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStuc_M4x4_F32(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttribCore(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttrib(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttribIndexed(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttribIndexedArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttribArray(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucObjectData(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucAttribActive(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMesh(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucObject(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucBlendConfig(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucBlendOpt(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucBlendOptArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapOrIdx(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapArrEntry(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucFlatCutoffIdx(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucUsg(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucBlenderMatTable(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucBlenderMatTableArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixtyStrArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixtyI32Arr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixtyV3_F32(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixtyV3_F32Arr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixioShmCtx(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyShmDesc(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixthJobInfo(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyPixthJob(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapExport(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapDepEntry(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucMapDepPtrArr(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucOut(I32 size);
STUC_BLENDER_EXPORT
bool stucBlenderVerifyStucOutArr(I32 size);
