# ##### BEGIN GPL LICENSE BLOCK #####
#
#  Unique Material Colors Add-on
#  Copyright (C) 2025 You
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
# ##### END GPL LICENSE BLOCK #####

bl_info = {
    "name": "Unique Material Colors",
    "author": "You",
    "version": (1, 8),
    "blender": (3, 0, 0),
    "location": "View3D > N-Panel > Tool",
    "description": "Делает материалы уникальными, раскрашивает их и копирует/вставляет материалы",
    "category": "Object",
}

import bpy
import random

# --- Глобальная переменная для хранения скопированного материала ---
copied_material = None


# --- HSV → RGB ---
def hsv_to_rgb(h, s, v):
    if s == 0.0:
        return v, v, v
    i = int(h * 6.0)
    f = (h * 6.0) - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    i = i % 6
    if i == 0:
        return v, t, p
    if i == 1:
        return q, v, p
    if i == 2:
        return p, v, t
    if i == 3:
        return p, q, v
    if i == 4:
        return t, p, v
    if i == 5:
        return v, p, q


# --- Хелпер для назначения цвета материалу ---
def apply_color_to_material(mat, color):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    rgb = nodes.new(type='ShaderNodeRGB')
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    output = nodes.new(type='ShaderNodeOutputMaterial')

    rgb.location = (-400, 0)
    bsdf.location = (0, 0)
    output.location = (250, 0)

    rgb.outputs[0].default_value = color
    mat.diffuse_color = color

    links.new(rgb.outputs[0], bsdf.inputs['Base Color'])
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])


# --- Оператор 1: Сделать материалы уникальными ---
class OBJECT_OT_make_materials_unique(bpy.types.Operator):
    bl_idname = "object.make_materials_unique"
    bl_label = "Make Materials Unique"
    bl_description = "Делает материалы каждого выделенного объекта независимыми"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        processed = 0
        for obj in context.selected_objects:
            if obj.type != 'MESH':
                continue
            for slot in obj.material_slots:
                if slot.material:
                    if slot.material.users > 1:
                        slot.material = slot.material.copy()
                    processed += 1
        self.report({'INFO'}, f"Сделано уникальными: {processed} материалов")
        return {'FINISHED'}


# --- Оператор 2: Присвоить уникальные цвета ---
class OBJECT_OT_assign_unique_colors(bpy.types.Operator):
    bl_idname = "object.assign_unique_colors"
    bl_label = "Assign Unique Colors"
    bl_description = "Присваивает каждому материалу уникальный цвет"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
        if not selected_objects:
            self.report({'WARNING'}, "Нет выделенных объектов типа MESH")
            return {'CANCELLED'}

        processed_materials = set()
        assigned_count = 0

        for obj in selected_objects:
            for slot in obj.material_slots:
                mat = slot.material
                if mat is None or mat in processed_materials:
                    continue

                processed_materials.add(mat)

                h = random.random()
                color = (*hsv_to_rgb(h, 0.85, 0.9), 1.0)
                apply_color_to_material(mat, color)

                mat.name = f"Col_Mat_{assigned_count:03d}"
                assigned_count += 1

        self.report({'INFO'}, f"Окрашено материалов: {assigned_count}")
        return {'FINISHED'}


# --- Оператор 3: Наложить уникальные рандомные цвета на материалы (кнопка) ---
class OBJECT_OT_apply_random_unique_material_colors(bpy.types.Operator):
    bl_idname = "object.apply_random_unique_material_colors"
    bl_label = "Random Unique Material Colors"
    bl_description = "Накладывает уникальные случайные цвета на материалы выделенных объектов"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
        if not selected_objects:
            self.report({'WARNING'}, "Нет выделенных объектов типа MESH")
            return {'CANCELLED'}

        materials = []
        seen = set()
        for obj in selected_objects:
            for slot in obj.material_slots:
                mat = slot.material
                if mat and mat.name not in seen:
                    seen.add(mat.name)
                    materials.append(mat)

        if not materials:
            self.report({'WARNING'}, "У выделенных объектов нет материалов")
            return {'CANCELLED'}

        # Раскладываем оттенки равномерно + небольшое случайное смещение, чтобы цвета были и уникальными, и разнообразными.
        base_offset = random.random()
        random.shuffle(materials)
        total = len(materials)

        for index, mat in enumerate(materials):
            h = (base_offset + index / total) % 1.0
            s = random.uniform(0.75, 0.95)
            v = random.uniform(0.8, 0.95)
            color = (*hsv_to_rgb(h, s, v), 1.0)
            apply_color_to_material(mat, color)

        self.report({'INFO'}, f"Случайно окрашено уникальных материалов: {total}")
        return {'FINISHED'}


# --- Оператор 4: Копировать активный материал ---
class OBJECT_OT_copy_active_material(bpy.types.Operator):
    bl_idname = "object.copy_active_material"
    bl_label = "Copy Active Material"
    bl_description = "Копирует материал из активного слота для последующей вставки"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global copied_material
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "Активный объект не является MESH")
            return {'CANCELLED'}

        mat_index = obj.active_material_index
        if mat_index >= len(obj.material_slots):
            self.report({'WARNING'}, "Нет активного материала")
            return {'CANCELLED'}

        active_mat = obj.material_slots[mat_index].material
        if not active_mat:
            self.report({'WARNING'}, "Активный слот пуст")
            return {'CANCELLED'}

        copied_material = active_mat
        self.report({'INFO'}, f"Скопирован материал: {active_mat.name}")
        return {'FINISHED'}


# --- Оператор 5: Вставить скопированный материал ---
class OBJECT_OT_paste_copied_material(bpy.types.Operator):
    bl_idname = "object.paste_copied_material"
    bl_label = "Paste Copied Material"
    bl_description = "Вставляет скопированный материал во все слоты выделенных объектов"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global copied_material
        if copied_material is None:
            self.report({'WARNING'}, "Нет скопированного материала. Сначала нажмите 'Copy Active Material'")
            return {'CANCELLED'}

        if copied_material.name not in bpy.data.materials:
            self.report({'WARNING'}, "Скопированный материал был удалён")
            copied_material = None
            return {'CANCELLED'}

        replaced_count = 0
        for obj in context.selected_objects:
            if obj.type != 'MESH':
                continue
            for slot in obj.material_slots:
                if slot.material != copied_material:
                    slot.material = copied_material
                    replaced_count += 1

        self.report({'INFO'}, f"Материал '{copied_material.name}' применён к {replaced_count} слотам")
        return {'FINISHED'}


# --- Панель: вкладка "Tool" ---
class VIEW3D_PT_unique_color_panel(bpy.types.Panel):
    bl_label = "🎨 Material Tools"
    bl_idname = "VIEW3D_PT_unique_color_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Tool'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.selected_objects

    def draw(self, context):
        layout = self.layout

        layout.operator(OBJECT_OT_make_materials_unique.bl_idname, icon='COPY_ID')
        layout.operator(OBJECT_OT_assign_unique_colors.bl_idname, icon='COLOR')
        layout.operator(OBJECT_OT_apply_random_unique_material_colors.bl_idname, icon='MOD_RANDOMIZE')
        layout.separator()

        # Копирование материала
        layout.operator(OBJECT_OT_copy_active_material.bl_idname, icon='COPYDOWN')

        # Вставка материала
        layout.operator(OBJECT_OT_paste_copied_material.bl_idname, icon='PASTEDOWN')


# --- Регистрация ---
classes = (
    OBJECT_OT_make_materials_unique,
    OBJECT_OT_assign_unique_colors,
    OBJECT_OT_apply_random_unique_material_colors,
    OBJECT_OT_copy_active_material,
    OBJECT_OT_paste_copied_material,
    VIEW3D_PT_unique_color_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    global copied_material
    copied_material = None
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
