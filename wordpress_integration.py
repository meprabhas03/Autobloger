import logging
from typing import Dict, Optional
import requests
from requests.auth import HTTPBasicAuth
import json

logger = logging.getLogger(__name__)


class WordPressIntegration:
    """Handle WordPress blog posting via REST API."""
    
    def __init__(self, site_url: str, username: str, password: str):
        """
        Initialize WordPress integration.
        
        Args:
            site_url: WordPress site URL (e.g., https://myblog.com)
            username: WordPress username
            password: WordPress app password or password
        """
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_base = f"{self.site_url}/wp-json/wp/v2"
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(username, password)
        self.session.headers.update({
            'Content-Type': 'application/json'
        })
    
    def post_blog(self, blog_data: Dict) -> bool:
        """
        Post a blog to WordPress.
        
        Args:
            blog_data: Dictionary with:
                - title: Post title
                - content: Post content (HTML supported)
                - tags: List of tag names
                - category: Category name
                - status: 'draft' or 'publish' (default: 'draft')
                - featured_media: Featured image URL (optional)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get or create category
            category_id = None
            if 'category' in blog_data:
                category_id = self._get_or_create_category(blog_data['category'])
            
            # Get or create tags
            tag_ids = []
            if 'tags' in blog_data and isinstance(blog_data['tags'], list):
                tag_ids = self._get_or_create_tags(blog_data['tags'])
            
            # Prepare post data
            post_data = {
                'title': blog_data.get('title', 'Untitled'),
                'content': blog_data.get('content', ''),
                'status': blog_data.get('status', 'draft'),
                'tags': tag_ids,
            }
            
            if category_id:
                post_data['categories'] = [category_id]
            
            # Handle featured image
            if 'featured_image_url' in blog_data:
                featured_media_id = self._upload_featured_image(
                    blog_data['featured_image_url']
                )
                if featured_media_id:
                    post_data['featured_media'] = featured_media_id
            
            # Create post
            endpoint = f"{self.api_base}/posts"
            response = self.session.post(
                endpoint,
                json=post_data,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                post_id = response.json().get('id')
                logger.info(f"Successfully posted to WordPress with ID: {post_id}")
                return True
            else:
                logger.error(f"WordPress error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error posting to WordPress: {e}")
            return False
    
    def _get_or_create_category(self, category_name: str) -> Optional[int]:
        """Get category ID or create if doesn't exist."""
        try:
            # Search for existing category
            endpoint = f"{self.api_base}/categories"
            response = self.session.get(
                endpoint,
                params={'search': category_name},
                timeout=30
            )
            
            if response.status_code == 200:
                categories = response.json()
                if categories:
                    return categories[0]['id']
            
            # Create new category if not found
            category_data = {'name': category_name}
            response = self.session.post(
                endpoint,
                json=category_data,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                return response.json().get('id')
            else:
                logger.warning(f"Could not create category: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error managing category: {e}")
            return None
    
    def _get_or_create_tags(self, tag_names: list) -> list:
        """Get or create tags and return their IDs."""
        tag_ids = []
        
        for tag_name in tag_names:
            try:
                # Search for existing tag
                endpoint = f"{self.api_base}/tags"
                response = self.session.get(
                    endpoint,
                    params={'search': tag_name},
                    timeout=30
                )
                
                if response.status_code == 200:
                    tags = response.json()
                    if tags:
                        tag_ids.append(tags[0]['id'])
                        continue
                
                # Create new tag if not found
                tag_data = {'name': tag_name}
                response = self.session.post(
                    endpoint,
                    json=tag_data,
                    timeout=30
                )
                
                if response.status_code in [200, 201]:
                    tag_ids.append(response.json().get('id'))
                else:
                    logger.warning(f"Could not create tag: {tag_name}")
                    
            except Exception as e:
                logger.error(f"Error managing tag {tag_name}: {e}")
        
        return tag_ids
    
    def _upload_featured_image(self, image_url: str) -> Optional[int]:
        """Upload featured image to WordPress."""
        try:
            # Download image
            response = requests.get(image_url, timeout=30)
            if response.status_code != 200:
                logger.warning(f"Could not download image: {image_url}")
                return None
            
            # Upload to WordPress media library
            endpoint = f"{self.api_base}/media"
            files = {
                'file': (image_url.split('/')[-1], response.content)
            }
            
            response = self.session.post(
                endpoint,
                files=files,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                media_id = response.json().get('id')
                logger.info(f"Uploaded featured image with ID: {media_id}")
                return media_id
            else:
                logger.warning(f"Could not upload image: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error uploading featured image: {e}")
            return None
    
    def get_posts(self, status: str = 'publish') -> list:
        """Retrieve posts from WordPress."""
        try:
            endpoint = f"{self.api_base}/posts"
            response = self.session.get(
                endpoint,
                params={'status': status},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Error retrieving posts: {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting posts: {e}")
            return []
    
    def verify_connection(self) -> bool:
        """Verify WordPress connection."""
        try:
            response = self.session.get(
                f"{self.api_base}/posts",
                timeout=30
            )
            is_valid = response.status_code in [200, 401, 403]
            if is_valid:
                logger.info("WordPress connection verified")
            else:
                logger.error(f"WordPress connection failed: {response.status_code}")
            return is_valid
        except Exception as e:
            logger.error(f"WordPress connection error: {e}")
            return False