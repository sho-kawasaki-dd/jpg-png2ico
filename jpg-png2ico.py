import argparse
from pathlib import Path
from PIL import Image

# 改修前の変換関数
def create_multisize_ico(input_path_str: str, output_path_str: str = None):
    # 文字列をPathオブジェクトに変換
    input_path = Path(input_path_str)
    
    if not input_path.exists():
        print(f"Error: {input_path} が見つかりません。")
        return

    # 出力パスの設定（指定がない場合は拡張子を .ico に変更）
    if output_path_str:
        output_path = Path(output_path_str)
    else:
        output_path = input_path.with_suffix(".ico")

    # 画像の処理
    with Image.open(input_path) as img:
        # スケーリング（100%, 125%, 150%, 200%など）に対応するサイズリスト
        icon_sizes = [
            (16, 16), (20, 20), (24, 24), (32, 32), 
            (40, 40), (48, 48), (64, 64), (96, 96), 
            (128, 128), (256, 256)
        ]
        
        # 透過情報を維持するためRGBAに変換
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        # 保存（PillowはPathオブジェクトをそのまま受け取れます）
        img.save(output_path, format='ICO', sizes=icon_sizes)
        print(f"成功: {output_path.name} を作成しました。")
        print(f"保存先: {output_path.absolute()}")

# 改修後の変換関数（トリミングと正方形化を追加）
def create_trimmed_square_ico(input_path_str: str, output_path_str: str = None):
    # パス処理
    input_path = Path(input_path_str)
    
    if not input_path.exists():
        print(f"Error: {input_path} が見つかりません。")
        return
    
    # 入力ファイルがJPEGまたはPNGかのバリデーション
    if not input_path.suffix.lower() in ['.jpg', '.jpeg', '.png']:
        print(f"Error: {input_path} はJPEGまたはPNGファイルではありません。")
        return

    # 出力パスの設定
    if output_path_str:
        output_path = Path(output_path_str)
    else:
        output_path = input_path.with_suffix(".ico")

    # 画像の処理
    with Image.open(input_path) as img:
        # 透過情報を維持するためRGBAに変換（必須）
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        # --- 1. 不要な透過部分のトリミング (Autocrop) ---
        # アルファチャンネルが0でない部分の境界ボックス（bbox）を取得
        bbox = img.getbbox()
        if bbox:
            # bboxがあれば、トリミングする
            trimmed_img = img.crop(bbox)
        else:
            # 画像が完全に透過している場合など、bboxがない場合は元のまま
            trimmed_img = img

        # --- 2. 正方形にパディング (透過キャンバスの中央に配置) ---
        # トリミング後のサイズを取得
        width, height = trimmed_img.size
        # 大きい方の値を求める（新しい正方形の1辺）
        max_dim = max(width, height)

        # 完全に透過した新しい正方形のキャンバスを作成
        # (max_dim, max_dim) のサイズで、透過色 (0, 0, 0, 0) で初期化
        square_img = Image.new('RGBA', (max_dim, max_dim), (0, 0, 0, 0))

        # トリミングした画像を中央に配置する（ペーストする）
        # ペースト位置（左上隅の座標）を計算
        paste_x = (max_dim - width) // 2
        paste_y = (max_dim - height) // 2
        square_img.paste(trimmed_img, (paste_x, paste_y))

        # --- 3. ICOファイルとして保存 ---
        # スケーリングに対応するサイズリスト
        icon_sizes = [
            (16, 16), (20, 20), (24, 24), (32, 32), 
            (40, 40), (48, 48), (64, 64), (96, 96), 
            (128, 128), (256, 256)
        ]

        # 保存（新しい、トリミング・正方形化された画像に対して）
        square_img.save(output_path, format='ICO', sizes=icon_sizes)
        print(f"成功: {output_path.name} を作成しました。")
        print(f"保存先: {output_path.absolute()}")

def get_arguments():
    parser = argparse.ArgumentParser(description="JPG/PNG から ICO ファイルを作成するツール")
    parser.add_argument("input_file", help="入力画像ファイルのパス (JPG/PNG)")
    parser.add_argument("-o", "--output", help="出力ICOファイルのパス (省略した場合は入力ファイルと同じ場所に拡張子を .ico に変更して保存)")
    return parser.parse_args()

if __name__ == "__main__":
    args = get_arguments()
    create_trimmed_square_ico(args.input_file, args.output)