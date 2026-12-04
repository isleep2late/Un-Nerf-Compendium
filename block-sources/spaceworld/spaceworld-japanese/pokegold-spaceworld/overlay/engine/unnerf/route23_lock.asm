Route23LockStart:

Route23_ScriptLoader::
	ld a, [wYCoord]
	cp 10
	ret nz
	ld a, [wXCoord]
	cp 55
	ret nz
	jp CheckLabDoor.jump

Route23LockEnd:
