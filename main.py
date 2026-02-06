import math
import time
import sys
import os

def smooth_min(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * h * k * (1.0 / 6.0)

def rotate_y(p, angle):
    c, s = math.cos(angle), math.sin(angle)
    return (c * p[0] + s * p[2], p[1], -s * p[0] + c * p[2])

def rotate_z(p, angle):
    c, s = math.cos(angle), math.sin(angle)
    return (c * p[0] - s * p[1], s * p[0] + c * p[1], p[2])

def sphere_sdf(p, radius):
    return math.sqrt(p[0]**2 + p[1]**2 + p[2]**2) - radius

def torus_sdf(p, params):
    q = (math.sqrt(p[0]**2 + p[2]**2) - params[0], p[1])
    return math.sqrt(q[0]**2 + q[1]**2) - params[1]

def box_sdf(p, bounds):
    q = (abs(p[0]) - bounds[0], abs(p[1]) - bounds[1], abs(p[2]) - bounds[2])
    return math.sqrt(max(q[0], 0)**2 + max(q[1], 0)**2 + max(q[2], 0)**2) + min(max(q[0], max(q[1], q[2])), 0)

def scene_sdf(p, t):
    p1 = rotate_y(p, t * 0.7)
    p1 = rotate_z(p1, t * 0.5)
    cube = box_sdf(p1, (0.7, 0.7, 0.7))
    
    p2 = rotate_y(p, -t * 0.3)
    torus = torus_sdf(p2, (1.2, 0.15))
    
    p3 = (p[0], p[1] + math.sin(t * 1.5) * 0.8, p[2])
    sphere = sphere_sdf(p3, 0.5)
    
    return smooth_min(smooth_min(cube, torus, 0.5), sphere, 0.4)

def calculate_normal(p, t):
    epsilon = 0.001
    center = scene_sdf(p, t)
    gradient = (
        scene_sdf((p[0] + epsilon, p[1], p[2]), t) - center,
        scene_sdf((p[0], p[1] + epsilon, p[2]), t) - center,
        scene_sdf((p[0], p[1], p[2] + epsilon), t) - center
    )
    mag = math.sqrt(gradient[0]**2 + gradient[1]**2 + gradient[2]**2)
    return (gradient[0]/mag, gradient[1]/mag, gradient[2]/mag)

def raymarch():
    width, height = 120, 50
    aspect_ratio = width / height
    gradient = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
    
    time_val = 0
    
    try:
        while True:
            frame = []
            for y in range(height):
                row = []
                for x in range(width):
                    uv_x = (x - width / 2) / (height / 2) * aspect_ratio
                    uv_y = -(y - height / 2) / (height / 2)
                    
                    ray_origin = (0, 0, -5)
                    ray_dir = (uv_x, uv_y, 1.5)
                    ray_mag = math.sqrt(ray_dir[0]**2 + ray_dir[1]**2 + ray_dir[2]**2)
                    ray_dir = (ray_dir[0]/ray_mag, ray_dir[1]/ray_mag, ray_dir[2]/ray_mag)
                    
                    total_dist = 0
                    hit = False
                    
                    for _ in range(64):
                        pos = (
                            ray_origin[0] + ray_dir[0] * total_dist,
                            ray_origin[1] + ray_dir[1] * total_dist,
                            ray_origin[2] + ray_dir[2] * total_dist
                        )
                        dist = scene_sdf(pos, time_val)
                        total_dist += dist
                        
                        if dist < 0.005:
                            hit = True
                            break
                        if total_dist > 20:
                            break
                    
                    if hit:
                        pos = (
                            ray_origin[0] + ray_dir[0] * total_dist,
                            ray_origin[1] + ray_dir[1] * total_dist,
                            ray_origin[2] + ray_dir[2] * total_dist
                        )
                        normal = calculate_normal(pos, time_val)
                        
                        light_pos = (math.sin(time_val) * 4, 3, math.cos(time_val) * 4)
                        light_dir = (
                            light_pos[0] - pos[0],
                            light_pos[1] - pos[1],
                            light_pos[2] - pos[2]
                        )
                        light_mag = math.sqrt(light_dir[0]**2 + light_dir[1]**2 + light_dir[2]**2)
                        light_dir = (light_dir[0]/light_mag, light_dir[1]/light_mag, light_dir[2]/light_mag)
                        
                        diffuse = max(normal[0]*light_dir[0] + normal[1]*light_dir[1] + normal[2]*light_dir[2], 0)
                        
                        shadow_origin = (
                            pos[0] + normal[0] * 0.02,
                            pos[1] + normal[1] * 0.02,
                            pos[2] + normal[2] * 0.02
                        )
                        shadow_dist = 0
                        shadow_factor = 1.0
                        
                        for _ in range(32):
                            shadow_pos = (
                                shadow_origin[0] + light_dir[0] * shadow_dist,
                                shadow_origin[1] + light_dir[1] * shadow_dist,
                                shadow_origin[2] + light_dir[2] * shadow_dist
                            )
                            shadow_step = scene_sdf(shadow_pos, time_val)
                            
                            if shadow_step < 0.005:
                                shadow_factor = 0.2
                                break
                            
                            shadow_factor = min(shadow_factor, 8.0 * shadow_step / shadow_dist)
                            shadow_dist += shadow_step
                            
                            if shadow_dist > light_mag:
                                break
                        
                        ambient = 0.15
                        lighting = ambient + diffuse * shadow_factor * (1.0 - ambient)
                        
                        view_dir = (-ray_dir[0], -ray_dir[1], -ray_dir[2])
                        reflect_dir = (
                            2 * normal[0] * (normal[0]*view_dir[0] + normal[1]*view_dir[1] + normal[2]*view_dir[2]) - view_dir[0],
                            2 * normal[1] * (normal[0]*view_dir[0] + normal[1]*view_dir[1] + normal[2]*view_dir[2]) - view_dir[1],
                            2 * normal[2] * (normal[0]*view_dir[0] + normal[1]*view_dir[1] + normal[2]*view_dir[2]) - view_dir[2]
                        )
                        specular = max(reflect_dir[0]*light_dir[0] + reflect_dir[1]*light_dir[1] + reflect_dir[2]*light_dir[2], 0) ** 16
                        
                        lighting += specular * 0.5
                        lighting = min(lighting, 1.0)
                        
                        char_index = int(lighting * (len(gradient) - 1))
                        row.append(gradient[char_index])
                    else:
                        row.append(" ")
                
                frame.append("".join(row))
            
            sys.stdout.write("\x1b[H\x1b[2J" + "\n".join(frame))
            sys.stdout.flush()
            
            time_val += 0.08
            time.sleep(0.033)
            
    except KeyboardInterrupt:
        sys.stdout.write("\x1b[?25h")
        sys.stdout.flush()

if __name__ == "__main__":
    sys.stdout.write("\x1b[?25l")
    os.system('clear' if os.name != 'nt' else 'cls')
    raymarch()