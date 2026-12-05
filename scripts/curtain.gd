extends CanvasLayer
## GEÇİŞ PERDESİ (GDD §16.1): oda/sahne geçişlerinde kısa koyu lacivert perde.
## Yeni sahne kurulurken ve ilk kareleri çizilirken oluşan takılma perdenin arkasında kalır.

const OUT_T := 0.14
const IN_T := 0.22
const HOLD_FRAMES := 4   # yeni sahnenin ilk birkaç karesi perde arkasında çizilir

var busy := false
var _rect: ColorRect


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rect = ColorRect.new()
	_rect.color = Color(0.02, 0.03, 0.08, 0.0)
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_rect)


## Perdeyi kapat, sahneyi değiştir, birkaç kare bekle, perdeyi aç
func go(path: String) -> void:
	if busy:
		return
	busy = true
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_rect, "color:a", 1.0, OUT_T)
	await tw.finished
	get_tree().change_scene_to_file(path)
	for i in HOLD_FRAMES:
		await get_tree().process_frame
	var tw2 := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw2.tween_property(_rect, "color:a", 0.0, IN_T)
	await tw2.finished
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	busy = false
