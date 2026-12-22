class_name DungeonGenerator
extends RefCounted
## TinyKeep-style dungeon for Godot 4. Same seed = same map on the same Godot version.
## Seeds do not match scripts/dungeon.py, which uses another random generator.
##
##   var d := DungeonGenerator.generate(7)
##   for y in d.height: for x in d.width: if d.grid[y * d.width + x] != DungeonGenerator.WALL: ...

enum { WALL, MAIN, SIDE, CORRIDOR }


static func generate(map_seed: int, count := 60, main_ratio := 0.3, loops := 0.15,
		radius := 14.0, room_min := 4, room_max := 13, corridor := 2, gap := 1) -> Dictionary:
	assert(count >= 4 and room_min >= 2 and room_max >= room_min and corridor >= 1)
	var rng := RandomNumberGenerator.new()
	rng.seed = map_seed
	var rooms: Array[Rect2i] = []
	for i in count:
		@warning_ignore("integer_division")
		var w := (rng.randi_range(room_min, room_max) + rng.randi_range(room_min, room_max)) / 2
		@warning_ignore("integer_division")
		var h := (rng.randi_range(room_min, room_max) + rng.randi_range(room_min, room_max)) / 2
		var p := Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		rooms.append(Rect2i(roundi(p.x - w / 2.0), roundi(p.y - h / 2.0), w, h))
	if not _separate(rooms, gap):
		push_error("DungeonGenerator: rooms did not separate (seed %d)" % map_seed)
		return {}
	var box := rooms[0]
	for r in rooms:
		box = box.merge(r)
	for i in count:
		rooms[i].position += Vector2i(2, 2) - box.position
	var width := box.size.x + 4
	var height := box.size.y + 4

	var order := range(count)
	order.sort_custom(func(a: int, b: int) -> bool:
		var aa := rooms[a].get_area()
		var ab := rooms[b].get_area()
		return aa > ab if aa != ab else a < b)
	var main := order.slice(0, maxi(3, roundi(count * main_ratio)))
	main.sort()
	var centre := PackedVector2Array()
	for i: int in main:
		@warning_ignore("integer_division")
		centre.append(Vector2(rooms[i].position + rooms[i].size / 2))

	var edges := _delaunay_edges(centre)
	edges.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		var da := centre[a.x].distance_squared_to(centre[a.y])
		var db := centre[b.x].distance_squared_to(centre[b.y])
		return da < db if da != db else a < b)
	var parent := range(main.size())
	var links: Array[Vector2i] = []
	var rest: Array[Vector2i] = []
	for e in edges:
		var a := _find(parent, e.x)
		var b := _find(parent, e.y)
		if a != b:
			parent[a] = b
			links.append(e)
		else:
			rest.append(e)
	var extra := 0
	if loops > 0.0 and not rest.is_empty():
		extra = mini(rest.size(), maxi(1, roundi(rest.size() * loops)))
		for i in extra:
			links.append(rest.pop_at(rng.randi_range(0, rest.size() - 1)))

	var grid := PackedByteArray()
	grid.resize(width * height)
	for l in links:
		var a := Vector2i(centre[l.x])
		var b := Vector2i(centre[l.y])
		var knee := Vector2i(b.x, a.y) if rng.randf() < 0.5 else Vector2i(a.x, b.y)
		for leg: Array in [[a, knee], [knee, b]]:
			var from: Vector2i = leg[0].min(leg[1])
			var to: Vector2i = leg[0].max(leg[1])
			for y in range(maxi(from.y, 1), mini(to.y + corridor, height - 1)):
				for x in range(maxi(from.x, 1), mini(to.x + corridor, width - 1)):
					grid[y * width + x] = CORRIDOR
	var out: Array[Dictionary] = []
	for i in count:
		var r := rooms[i]
		var kind := MAIN if i in main else WALL
		if kind == WALL:
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					if grid[y * width + x] == CORRIDOR:
						kind = SIDE
		if kind == WALL:
			continue
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				grid[y * width + x] = kind
		out.append({"rect": r, "kind": kind})
	var ends := Vector2i(0, 1)
	for a in centre.size():
		for b in range(a + 1, centre.size()):
			if centre[a].distance_squared_to(centre[b]) > centre[ends.x].distance_squared_to(centre[ends.y]):
				ends = Vector2i(a, b)
	return {"seed": map_seed, "width": width, "height": height, "grid": grid, "rooms": out, "loops": extra,
		"start": Vector2i(centre[ends.x]), "exit": Vector2i(centre[ends.y])}


## Empty when the map is valid. Run it on every map before the player sees it.
static func problems(d: Dictionary) -> PackedStringArray:
	if d.is_empty():
		return ["no map"]
	var out := PackedStringArray()
	var w: int = d.width
	var h: int = d.height
	var grid: PackedByteArray = d.grid
	var seen := PackedByteArray()
	seen.resize(grid.size())
	var todo: Array[Vector2i] = [d.start]
	seen[d.start.y * w + d.start.x] = 1
	var reached := 0
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back()
		reached += 1
		for s: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n := c + s
			if n.x < 0 or n.y < 0 or n.x >= w or n.y >= h:
				continue
			var k := n.y * w + n.x
			if grid[k] != WALL and seen[k] == 0:
				seen[k] = 1
				todo.append(n)
	var floor_count := grid.size() - grid.count(WALL)
	if reached != floor_count:
		out.append("%d floor tiles cannot be reached" % (floor_count - reached))
	if seen[d.exit.y * w + d.exit.x] == 0:
		out.append("exit cannot be reached")
	for x in w:
		if grid[x] != WALL or grid[(h - 1) * w + x] != WALL:
			out.append("border is open")
			break
	for y in h:
		if grid[y * w] != WALL or grid[y * w + w - 1] != WALL:
			out.append("border is open")
			break
	return out


static func _separate(rooms: Array[Rect2i], gap: int) -> bool:
	for pass_index in 5000:
		var moved := false
		for i in rooms.size():
			for j in range(i + 1, rooms.size()):
				var a := rooms[i]
				var b := rooms[j]
				var o := a.end.min(b.end) - a.position.max(b.position) + Vector2i(gap, gap)
				if o.x <= 0 or o.y <= 0:
					continue
				moved = true
				var k := 0 if o.x <= o.y else 1
				var a_low := 2 * a.position[k] + a.size[k] <= 2 * b.position[k] + b.size[k]
				@warning_ignore("integer_division")
				var half := o[k] / 2
				var low := i if a_low else j
				var high := j if a_low else i
				rooms[low].position[k] -= half
				rooms[high].position[k] += o[k] - half
		if not moved:
			return true
	return false


static func _delaunay_edges(points: PackedVector2Array) -> Array[Vector2i]:
	var found := {}
	var tri := Geometry2D.triangulate_delaunay(points)
	for t in range(0, tri.size(), 3):
		for e: Array in [[0, 1], [1, 2], [0, 2]]:
			var a := tri[t + e[0]]
			var b := tri[t + e[1]]
			found[Vector2i(mini(a, b), maxi(a, b))] = true
	if found.is_empty():  # all centres on one line: chain them in order
		var order := range(points.size())
		order.sort_custom(func(a: int, b: int) -> bool: return points[a] < points[b])
		for i in order.size() - 1:
			found[Vector2i(mini(order[i], order[i + 1]), maxi(order[i], order[i + 1]))] = true
	var out: Array[Vector2i] = []
	out.assign(found.keys())
	return out


static func _find(parent: Array, x: int) -> int:
	while parent[x] != x:
		x = parent[x]
	return x
