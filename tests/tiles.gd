extends SceneTree
## Paints a shape with holes and inner corners, then checks that Godot chose the tile drawn for each neighbourhood.
## Arguments: the .tres, the number of columns in the sheet, blob47 or bitmask16.

const AROUND: Dictionary[Vector2i, int] = {
	Vector2i(0, -1): 1, Vector2i(1, 0): 2, Vector2i(0, 1): 4, Vector2i(-1, 0): 8,
	Vector2i(1, -1): 16, Vector2i(1, 1): 32, Vector2i(-1, 1): 64, Vector2i(-1, -1): 128}


func trim(mask: int, blob: bool) -> int:
	if not blob:
		return mask & 15
	for corner: Array in [[16, 3], [32, 6], [64, 12], [128, 9]]:
		if mask & int(corner[1]) != int(corner[1]):
			mask &= ~int(corner[0])
	return mask


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var blob := args[2] == "blob47"
	var tiles: TileSet = load("res://" + args[0])
	var masks: Array[int] = []
	for m in 256 if blob else 16:
		if trim(m, blob) == m:
			masks.append(m)
	var layer := TileMapLayer.new()
	layer.tile_set = tiles
	var cells: Array[Vector2i] = []
	var shape := ["111111..", "1111111.", "11.11111", "11111.11", ".1111111", "..1...1.", "..11111."]
	for y in shape.size():
		for x in shape[y].length():
			if shape[y][x] == "1":
				cells.append(Vector2i(x, y))
	layer.set_cells_terrain_connect(cells, 0, 0)
	var wrong := 0
	for c in cells:
		var want := 0
		for d in AROUND:
			if c + d in cells:
				want |= AROUND[d]
		var at := layer.get_cell_atlas_coords(c)
		var i := at.y * int(args[1]) + at.x
		var got := masks[mini(i, masks.size() - 1)] if at.x >= 0 else -1    # extra versions of the full tile come last
		if got != trim(want, blob):
			wrong += 1
	var size: Vector2i = (tiles.get_source(0) as TileSetAtlasSource).texture_region_size
	print("TILES %d cells, %d wrong, cell size %s" % [cells.size(), wrong, tiles.tile_size])
	layer.free()
	quit(1 if wrong or tiles.tile_size != size else 0)
