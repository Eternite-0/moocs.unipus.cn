"""详细分析每个课程链接的图标状态"""

from DrissionPage import ChromiumPage

page = ChromiumPage()

print("连接成功")

# 获取所有课程链接
all_links = page.eles('tag:a')
course_links = []
for link in all_links:
    href = link.attr('href') or ''
    text = link.text or ''
    if 'task' in href and text.strip() and 'Movie' in text or 'Assignment' in text or 'Introduction' in text or 'Exploration' in text or 'Strategy' in text or 'Analysis' in text:
        course_links.append(link)

print(f"找到 {len(course_links)} 个课程链接\n")

# 详细分析前10个和第11-15个的图标
print("=== 详细分析课程图标 ===\n")

def analyze_link(link, index):
    text = link.text.strip()[:40]
    
    # 查找所有祖先元素中的图标
    icons_found = []
    
    # 从链接本身开始向上查找
    element = link
    for level in range(5):  # 向上查找5级
        if not element:
            break
            
        # 查找当前元素内的所有 i 标签
        icons = element.eles('tag:i', timeout=0.1)
        for icon in icons:
            icon_class = icon.attr('class') or ''
            if icon_class and 'es-icon' in icon_class:
                # 记录图标信息
                icons_found.append(f"L{level}: {icon_class}")
        
        element = element.parent()
    
    # 打印结果
    print(f"{index:2}. {text}")
    if icons_found:
        for icon_info in icons_found[:3]:  # 只显示前3个
            print(f"    图标: {icon_info}")
    else:
        print(f"    未找到图标")
    print()

# 分析指定的链接
print("--- 已完成的课程 (1-5) ---")
for i in range(min(5, len(course_links))):
    if course_links[i].text.strip() not in ['目录', '笔记', '问答']:
        analyze_link(course_links[i], i+1)

print("\n--- 进行中的课程 (10) ---")
if len(course_links) > 9:
    analyze_link(course_links[9], 10)

print("\n--- 未完成的课程 (11-13) ---")
for i in range(10, min(13, len(course_links))):
    analyze_link(course_links[i], i+1)

print("\n分析完成!")
