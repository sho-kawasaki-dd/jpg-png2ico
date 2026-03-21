import argparse
from pathlib import Path
from PIL import Image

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

def get_arguments():
    parser = argparse.ArgumentParser(description="JPG/PNG から ICO ファイルを作成するツール")
    parser.add_argument("input_file", help="入力画像ファイルのパス (JPG/PNG)")
    parser.add_argument("-o", "--output", help="出力ICOファイルのパス (省略した場合は入力ファイルと同じ場所に拡張子を .ico に変更して保存)")
    return parser.parse_args()

if __name__ == "__main__":
    args = get_arguments()
    create_multisize_ico(args.input_file, args.output)